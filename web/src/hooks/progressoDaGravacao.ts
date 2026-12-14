// O player da gravação na folha da aula e o rastreio do que o aluno assistiu
// (docs/50 §4). A regra pura mora em `dominio/gravacaoAssistida.ts`; aqui fica o
// que precisa de DOM, relógio e rede.
//
// Quando manda:
// - a cada 25 a 35 s, sorteado (`proximoIntervaloMs`), se houver trecho novo;
// - ao pausar e ao terminar;
// - ao esconder a aba e ao sair da página, com `keepalive` (`http.ts`), para o
//   último minuto não morrer com a aba;
// - ao fechar a folha.
//
// O que NÃO faz, de propósito:
// - não manda na visualização da coordenação (docs/49): o middleware do
//   servidor recusaria com 403, e o que a coordenação assiste não é do aluno;
// - não manda quando a duração do arquivo não foi medida: o servidor não teria
//   como contar, e responderia 409;
// - não manda dois envios ao mesmo tempo da mesma aba: o servidor lê e grava
//   sem trava (api/app/gravacao_assistida.py), e dois juntos podem perder um.

import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useCallback, useEffect, useRef, useState } from 'react';
import type { RefObject } from 'react';

import {
  Rastreio,
  VELOCIDADE_MAXIMA,
  chaveDosPendentes,
  contaAgora,
  guardarPendentes,
  lerPendentes,
  proximoIntervaloMs,
} from '../dominio/gravacaoAssistida';
import * as api from '../servicos/api';
import { ErroApi } from '../servicos/http';
import * as sessao from '../servicos/sessao';
import type { AulaAoVivo, ProgressoRegistrado, VideoDaAula } from '../tipos/aulasAoVivo';
import { chavesAulasAoVivo } from './aulasAoVivo';

/** O link vale 4 h (`VALIDADE_DO_LINK`); depois de 3 h, abrir a folha pede outro. */
const LINK_FRESCO_MS = 3 * 60 * 60 * 1000;

/** Retomar onde parou só se parou longe das pontas: 5 s do começo é quem mal
 *  abriu, e 10 s do fim é quem terminou — recomeçar do fim seria estranho. */
const RETOMAR_DEPOIS_DE = 5;
const RETOMAR_ATE_FALTAR = 10;

/** Quantas vezes por folha o player pede link novo depois de um erro. O link
 *  vencido resolve na primeira; um arquivo que o navegador não toca falharia
 *  sempre, e sem teto viraria um laço de requisições. */
const LINKS_NOVOS_POR_FOLHA = 2;

/**
 * A chave fica FORA de `['me', 'aulas']` de propósito: invalidar a aba (quando a
 * gravação passa a contar) não pode trocar o link do vídeo que está tocando.
 */
export const chaveDoVideo = (aulaId: string) => ['me', 'gravacao', aulaId] as const;

export function useVideoDaAula(aulaId: string) {
  return useQuery({
    queryKey: chaveDoVideo(aulaId),
    queryFn: () => api.videoDaAulaMe(aulaId),
    staleTime: LINK_FRESCO_MS,
    retry: 1,
  });
}

function armazem(): Storage | null {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

export interface ProgressoDaGravacao {
  /** O que a tela mostra: o servidor mais o que esta sessão já tocou. */
  segundosVistos: number;
  /** A aula já conta na presença: ao vivo, ou a gravação cruzou o limiar. */
  jaConta: boolean;
  velocidade: number;
  trocarVelocidade: (v: number) => void;
  /** Visualização da coordenação, ou duração não medida: toca, mas não manda. */
  mede: boolean;
  /** O vídeo falhou mesmo com link novo. */
  naoToca: boolean;
  /** A coordenação vendo como o aluno (docs/49): o vídeo toca, nada é enviado. */
  visualizacao: boolean;
}

export function useProgressoDaGravacao(
  aula: AulaAoVivo,
  video: VideoDaAula | undefined,
  elemento: RefObject<HTMLVideoElement | null>,
  pedirOutroLink: () => void,
): ProgressoDaGravacao {
  const clienteQuery = useQueryClient();
  const visualizacao = sessao.emVisualizacao();
  const mede = !visualizacao && video?.duracaoSegundos != null;
  const alunoId = sessao.alunoId();
  const chave = mede && alunoId ? chaveDosPendentes(alunoId, aula.id) : null;

  const rastreio = useRef<Rastreio | null>(null);
  const enviando = useRef(false);
  const parado = useRef(false);
  const mandouAlgo = useRef(false);
  const retomarEm = useRef<number | null>(null);
  const linksNovos = useRef(0);
  const [naoToca, setNaoToca] = useState(false);
  const [segundosVistos, setSegundosVistos] = useState(0);
  const [registrado, setRegistrado] = useState<ProgressoRegistrado | null>(null);
  const [velocidade, setVelocidade] = useState(1);

  // O rastreio nasce UMA vez por folha, com o que o servidor já tinha e o que
  // ficou guardado na aba da última vez. Um link novo (o velho venceu) não o
  // recria: os trechos da sessão continuam valendo.
  if (video && !rastreio.current) {
    const guardados = chave ? lerPendentes(armazem() ?? memoriaVazia, chave) : [];
    rastreio.current = new Rastreio(video.trechos, guardados);
  }

  const atualizarTela = useCallback(() => {
    if (rastreio.current) setSegundosVistos(Math.floor(rastreio.current.segundosVistos()));
  }, []);

  const guardar = useCallback(() => {
    const r = rastreio.current;
    const a = armazem();
    if (r && chave && a) guardarPendentes(a, chave, r.naoEnviados());
  }, [chave]);

  const enviar = useCallback(
    (manterViva = false) => {
      const r = rastreio.current;
      const el = elemento.current;
      if (!mede || !r || parado.current) return;
      if (enviando.current) {
        // Sair da página com um envio no ar: o que não foi enviado fica na aba
        // e vai na próxima vez — mandar junto arriscaria a corrida do servidor.
        if (manterViva) guardar();
        return;
      }
      const trechos = r.retirar();
      if (!trechos.length) return;
      // Guardado ANTES de mandar: se a aba fechar com a requisição no ar, os
      // trechos vão na próxima abertura (o servidor junta, não soma de novo).
      const a = armazem();
      if (chave && a) guardarPendentes(a, chave, [...trechos, ...r.naoEnviados()]);
      enviando.current = true;
      const posicao = el ? el.currentTime : null;
      api
        .registrarProgressoMe(aula.id, { trechos, posicao }, { manterViva })
        .then((resposta) => {
          mandouAlgo.current = true;
          guardar();
          setRegistrado((antes) => {
            if (resposta.assistidaEm && !antes?.assistidaEm && aula.situacao === 'nao_assistiu') {
              // Cruzou o limiar agora: o calendário e a faixa do mês mudam.
              void clienteQuery.invalidateQueries({ queryKey: chavesAulasAoVivo.minhas });
            }
            return resposta;
          });
        })
        .catch((erro: unknown) => {
          r.devolver(trechos);
          guardar();
          // 409 é duração não medida; 404, a aula deixou de ser dele. Nos dois,
          // insistir não muda nada: para até a folha abrir de novo.
          if (erro instanceof ErroApi && (erro.status === 409 || erro.status === 404)) parado.current = true;
        })
        .finally(() => {
          enviando.current = false;
        });
    },
    [mede, elemento, aula.id, aula.situacao, chave, guardar, clienteQuery],
  );

  // O relógio do envio periódico, sorteado a cada volta.
  useEffect(() => {
    if (!mede) return;
    let relogio = 0;
    const agendar = () => {
      relogio = window.setTimeout(() => {
        enviar();
        agendar();
      }, proximoIntervaloMs());
    };
    agendar();
    return () => window.clearTimeout(relogio);
  }, [mede, enviar]);

  // O que ficou guardado da última vez vai logo, sem esperar o relógio.
  useEffect(() => {
    if (mede && rastreio.current?.temPendente()) enviar();
  }, [mede, enviar]);

  // Os eventos do player e da página.
  useEffect(() => {
    const el = elemento.current;
    if (!el || !video) return;

    const tique = () => {
      const r = rastreio.current;
      if (!r) return;
      r.tique(
        el.currentTime,
        contaAgora({
          tocando: !el.paused && !el.ended,
          buscando: el.seeking,
          mudo: el.muted,
          volume: el.volume,
          velocidade: el.playbackRate,
          visivel: document.visibilityState === 'visible' || document.pictureInPictureElement === el,
        }),
      );
      atualizarTela();
    };
    const interromper = () => rastreio.current?.interromper();
    const pausou = () => {
      interromper();
      enviar();
    };
    const mudouVelocidade = () => {
      // Os controles nativos podem passar de 2x (o Safari do Mac oferece): a
      // tela segura no teto em vez de deixar o aluno tocar sem contar.
      if (el.playbackRate > VELOCIDADE_MAXIMA) el.playbackRate = VELOCIDADE_MAXIMA;
      setVelocidade(el.playbackRate);
    };
    const carregou = () => {
      const alvo = retomarEm.current ?? video.ultimaPosicaoSegundos;
      retomarEm.current = null;
      const duracao = el.duration;
      if (alvo > RETOMAR_DEPOIS_DE && (!Number.isFinite(duracao) || alvo < duracao - RETOMAR_ATE_FALTAR)) {
        el.currentTime = alvo;
      }
    };
    const falhou = () => {
      // Quase sempre o link venceu (4 h) ou a rede caiu: pede outro e volta à
      // mesma posição quando o vídeo novo carregar.
      interromper();
      if (linksNovos.current >= LINKS_NOVOS_POR_FOLHA) {
        setNaoToca(true);
        return;
      }
      linksNovos.current += 1;
      retomarEm.current = el.currentTime;
      pedirOutroLink();
    };
    const escondeu = () => {
      if (document.visibilityState === 'hidden') enviar(true);
    };
    const saiu = () => enviar(true);

    el.addEventListener('timeupdate', tique);
    el.addEventListener('seeking', interromper);
    el.addEventListener('pause', pausou);
    el.addEventListener('ended', pausou);
    el.addEventListener('ratechange', mudouVelocidade);
    el.addEventListener('loadedmetadata', carregou);
    el.addEventListener('error', falhou);
    document.addEventListener('visibilitychange', escondeu);
    window.addEventListener('pagehide', saiu);
    return () => {
      el.removeEventListener('timeupdate', tique);
      el.removeEventListener('seeking', interromper);
      el.removeEventListener('pause', pausou);
      el.removeEventListener('ended', pausou);
      el.removeEventListener('ratechange', mudouVelocidade);
      el.removeEventListener('loadedmetadata', carregou);
      el.removeEventListener('error', falhou);
      document.removeEventListener('visibilitychange', escondeu);
      window.removeEventListener('pagehide', saiu);
    };
  }, [elemento, video, enviar, atualizarTela, pedirOutroLink]);

  // Fechar a folha manda o que falta e atualiza a aba (quanto já viu de cada
  // aula aparece na lista do dia). Pelo ref, e não pela dependência: o efeito
  // tem de rodar SÓ ao desmontar, e `enviar` muda de identidade quando o vídeo
  // carrega.
  const enviarAgora = useRef(enviar);
  enviarAgora.current = enviar;
  useEffect(
    () => () => {
      rastreio.current?.interromper();
      enviarAgora.current(true);
      if (mandouAlgo.current) void clienteQuery.invalidateQueries({ queryKey: chavesAulasAoVivo.minhas });
    },
    [clienteQuery],
  );

  // O número da tela começa no que o servidor já tinha, antes do primeiro play.
  useEffect(() => {
    atualizarTela();
  }, [atualizarTela]);

  const trocarVelocidade = useCallback(
    (v: number) => {
      const el = elemento.current;
      if (el) el.playbackRate = Math.min(v, VELOCIDADE_MAXIMA);
    },
    [elemento],
  );

  return {
    segundosVistos,
    jaConta: aula.situacao !== 'nao_assistiu' || Boolean(registrado?.assistidaEm ?? video?.assistidaEm),
    velocidade,
    trocarVelocidade,
    mede,
    naoToca,
    visualizacao,
  };
}

/** Sem `localStorage` (bloqueado pelo navegador), a leitura volta vazia. */
const memoriaVazia = { getItem: () => null, setItem: () => {}, removeItem: () => {} };
