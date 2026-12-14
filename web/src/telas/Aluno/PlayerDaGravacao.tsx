import { useCallback, useRef } from 'react';
import type { CSSProperties } from 'react';

import { VELOCIDADES, textoDoProgresso } from '../../dominio/gravacaoAssistida';
import { useProgressoDaGravacao, useVideoDaAula } from '../../hooks/progressoDaGravacao';
import type { AulaAoVivo, VideoDaAula } from '../../tipos/aulasAoVivo';

// A gravação da aula, tocando dentro da folha (docs/50). Substitui o link do
// YouTube: o que se assiste lá não se mede, e dois caminhos para a mesma aula
// seriam uma injustiça com quem assistiu pelo outro (docs/50 §5.6).
//
// O vídeo vem do S3 por um link assinado, direto para o navegador — o VPS só
// assina (docs/50 §3). Sem asset de terceiro: é a regra dos dados de menores
// (CLAUDE.md, armadilha 7), e é por ela que não é um embed do YouTube.
//
// Decisões de tela:
// - **O seletor de velocidade é da tela**, de 1x a 2x, e o dos controles
//   nativos fica escondido (`noplaybackrate`): o iPhone não tem seletor nos
//   controles dentro da página, e o do Chrome iria além do que conta.
// - **A regra vai escrita embaixo**, uma vez, sem cobrança: "conta assistindo
//   aqui, com a aba aberta e o som ligado". O aluno que tem o hábito do Canvas
//   precisa saber que lá não conta.

export function PlayerDaGravacao({ aula }: { aula: AulaAoVivo }) {
  const consulta = useVideoDaAula(aula.id);

  if (consulta.isPending) {
    return (
      <div className="alu-aulas__video alu-aulas__video--carregando" role="status" aria-busy="true">
        <span className="alu-so-leitor">Carregando a gravação</span>
      </div>
    );
  }
  if (consulta.isError) {
    return (
      <div className="alu-aulas__sem-gravacao-caixa" role="status">
        <p className="alu-aulas__aviso-texto">Não conseguimos abrir a gravação agora.</p>
        <button type="button" className="alu-tecla alu-tecla--fantasma" onClick={() => void consulta.refetch()}>
          Tentar de novo
        </button>
      </div>
    );
  }
  return <Player aula={aula} video={consulta.data} pedirOutroLink={consulta.refetch} />;
}

function Player({
  aula,
  video,
  pedirOutroLink,
}: {
  aula: AulaAoVivo;
  video: VideoDaAula;
  pedirOutroLink: () => unknown;
}) {
  const ref = useRef<HTMLVideoElement>(null);
  const outroLink = useCallback(() => void pedirOutroLink(), [pedirOutroLink]);
  const progresso = useProgressoDaGravacao(aula, video, ref, outroLink);
  const duracao = video.duracaoSegundos;
  const parte = duracao ? Math.min(100, (progresso.segundosVistos / duracao) * 100) : 0;

  return (
    <div className="alu-aulas__gravacao">
      {/* biome-ignore lint/a11y/useMediaCaption: a gravação da aula ao vivo não tem legenda nem transcrição — o BigBlueButton não gera, e gerar é outra frente (docs/50 §11). */}
      <video
        ref={ref}
        className="alu-aulas__video"
        src={video.url}
        controls
        playsInline
        preload="metadata"
        controlsList="nodownload noplaybackrate"
      />

      {progresso.naoToca ? (
        <p className="alu-aulas__gravacao-nota" role="status">
          O vídeo não abriu neste aparelho. Feche e abra a aula de novo; se continuar, avise a coordenação.
        </p>
      ) : null}

      <fieldset className="alu-aulas__velocidades">
        <legend className="alu-so-leitor">Velocidade</legend>
        {VELOCIDADES.map((v) => (
          <button
            key={v}
            type="button"
            className="alu-aulas__velocidade"
            aria-pressed={progresso.velocidade === v}
            onClick={() => progresso.trocarVelocidade(v)}
          >
            {String(v).replace('.', ',')}x
          </button>
        ))}
      </fieldset>

      {duracao != null && (
        <span
          className="alu-aulas__progresso"
          role="img"
          aria-label={`Você viu ${Math.round(parte)}% da gravação`}
          style={{ '--parte': `${parte}%`, '--limiar': `${video.limiar * 100}%` } as CSSProperties}
        >
          <span className="alu-aulas__progresso-visto" />
          {!progresso.jaConta && <span className="alu-aulas__progresso-limiar" />}
        </span>
      )}
      <p className="alu-aulas__gravacao-progresso" aria-live="polite">
        {textoDoProgresso({
          segundosVistos: progresso.segundosVistos,
          duracao,
          limiar: video.limiar,
          jaConta: progresso.jaConta,
        })}
      </p>
      {/* A regra do que conta só aparece quando algo conta: sem duração medida
          o texto acima já diz que não, e repetir a regra soaria como promessa. */}
      {progresso.visualizacao ? (
        <p className="alu-aulas__gravacao-nota">
          Na visualização da coordenação, o que você assistir aqui não conta para o aluno.
        </p>
      ) : duracao != null ? (
        <p className="alu-aulas__gravacao-nota">
          Conta o que você assistir aqui, com a aba aberta e o som ligado, até 2x. No Canvas ou no YouTube não conta.
        </p>
      ) : null}
    </div>
  );
}
