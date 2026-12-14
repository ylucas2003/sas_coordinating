import { useEffect, useId, useMemo, useRef, useState } from 'react';
import type { CSSProperties, KeyboardEvent } from 'react';

import {
  DIAS_DA_SEMANA,
  MESES,
  SITUACAO_POR_EXTENSO,
  TIPO_CURTO,
  TIPO_POR_EXTENSO,
  aulasPorDia,
  chaveDoDia,
  chaveDoMes,
  corDaMateria,
  dataLonga,
  diaDaEscola,
  diaPelaTecla,
  gradeDoMes,
  horaDaEscola,
  horarioDaAula,
  mensagemDoMes,
  mesmoMes,
  nomeDaAula,
  notaDaSituacao,
  partesDaChave,
  percentual,
  rotuloFalado,
  tituloDoMes,
} from '../../dominio/aulasAoVivo';
import { useMinhasAulas } from '../../hooks/aulasAoVivo';
import type { AulaAoVivo, PresencaDoAluno, SituacaoDaAula } from '../../tipos/aulasAoVivo';
import { PlayerDaGravacao } from './PlayerDaGravacao';
import { Folha } from './pecas/Folha';
import { Icone } from './pecas/Icone';

// A aba Aulas do aluno SAS (docs/47 §12): o calendário das aulas ao vivo do
// Canvas e a presença nelas. Só o SAS tem (capacidade `aluno.aulas`).
//
// O desenho é o "Aulas SAS" do Claude Design, de 08/12, e as decisões dele que
// não se deduzem do código:
//
// - **Desktop é grade; celular é ponto e lista.** No desktop cada dia tem
//   ~140px, e o chip da aula cabe com hora, matéria e o check. No celular o dia
//   tem ~51px: o calendário só marca (ponto cheio = entrou, vazado = não
//   entrou), e a lista do dia escolhido, abaixo, é quem diz o resto. As duas
//   versões vivem no mesmo DOM e o CSS escolhe — o mesmo corte de 900px do
//   casco, e nada de `matchMedia` em JavaScript.
// - **O verde é a presença, e só ela** (pedido do usuário em 08/12). A falta é
//   sempre neutra: vazada, sem cor de alerta e sem frase de cobrança. Desde a
//   gravação assistida no SAS (docs/50, decisão de 11/12), presença é ao vivo
//   OU pela gravação, e os dois são verdes: o GLIFO diz como — o check é ao
//   vivo, o play é a gravação. No ponto de 10px do celular, onde glifo não
//   cabe, a gravação é o ponto cheio com o miolo furado — cheio porque conta.
// - **O tira-dúvidas aparece, mas não conta.** A conta vem pronta do servidor
//   (`app/aulas_ao_vivo.py`).
// - **A faixa é do mês do calendário, em percentual** (pedido do usuário em
//   11/12). Trocar de mês troca a faixa junto; o servidor manda a conta de cada
//   mês, e daqui sai só o percentual.
// - **Não há "próxima aula".** O Canvas cria a sala quando a aula começa, então
//   não existe cronograma para mostrar (docs/47 §11.1). A camada de futuro do
//   desenho fica de fora, e a tela diz que mostra o que já aconteceu.
//
// Duas mudanças contra o desenho, e por quê:
// - a barra por matéria é CONTÍNUA, não um segmento por aula: o desenho tinha
//   ~15 aulas por matéria; um aluno de verdade tem ~100 na Matemática do ano, e
//   o segmento sumiria abaixo de um pixel;
// - o link e o botão usam a tecla e a cor de AÇÃO que o resto da área do aluno
//   usa (aluno-tokens.css), em vez dos tokens próprios que o desenho propunha
//   para a tecla neutra e o texto suave — eram o mesmo papel com outro valor.
//
// O player da gravação (docs/50) mora na folha da aula, em `PlayerDaGravacao`,
// e não na lista do dia: um vídeo tocando por cartão seria um por aula do dia.

/** As iniciais do cabeçalho: três letras no desktop, uma no celular. */
const INICIAIS_LARGAS = ['DOM', 'SEG', 'TER', 'QUA', 'QUI', 'SEX', 'SÁB'];
const INICIAIS_ESTREITAS = ['D', 'S', 'T', 'Q', 'Q', 'S', 'S'];

/** No celular, até três pontos por dia — o quarto não cabe nos 51px. */
const MARCAS_POR_DIA = 3;

interface MensagemDoCalendario {
  titulo: string;
  texto: string;
  acao?: { rotulo: string; aoClicar: () => void };
}

type Estado = 'carregando' | 'erro' | 'pronto';

export function Aulas() {
  const consulta = useMinhasAulas();
  const hoje = diaDaEscola(new Date());
  const [mesVisivel, setMesVisivel] = useState(() => partesDaChave(hoje));
  const [escolhido, setEscolhido] = useState<string | null>(null);
  const [aberta, setAberta] = useState<AulaAoVivo | null>(null);
  // O dia que precisa receber o foco depois do próximo render: a seta que sai
  // do mês troca a grade inteira, e a célula de destino ainda não existe no
  // instante do keydown.
  const focoPendente = useRef<string | null>(null);
  const refGrade = useRef<HTMLTableElement>(null);

  const aulas = consulta.data?.aulas;
  const porDia = useMemo(() => aulasPorDia(aulas ?? []), [aulas]);
  // A folha lê a aula da lista viva, não da cópia do clique: quando a gravação
  // passa do limiar, o hook invalida `['me','aulas']` e a situação da folha
  // aberta tem de virar junto com o calendário (docs/50 §6). A cópia só vale
  // se a aula sumir da lista no meio do caminho.
  const abertaAgora = aberta ? (aulas?.find((a) => a.id === aberta.id) ?? aberta) : null;
  const { ano, mes } = mesVisivel;
  const diaEscolhido =
    escolhido && mesmoMes(escolhido, ano, mes)
      ? escolhido
      : mesmoMes(hoje, ano, mes)
        ? hoje
        : chaveDoDia(ano, mes, 1);

  useEffect(() => {
    const alvo = focoPendente.current;
    if (!alvo) return;
    focoPendente.current = null;
    refGrade.current?.querySelector<HTMLElement>(`[data-dia="${alvo}"]`)?.focus();
  });

  function irPara(dia: string, focar = false) {
    const { ano: a, mes: m } = partesDaChave(dia);
    setMesVisivel({ ano: a, mes: m, dia: 1 });
    setEscolhido(dia);
    if (focar) focoPendente.current = dia;
  }

  function trocarMes(passo: number) {
    setMesVisivel(partesDaChave(chaveDoDia(ano, mes + passo, 1)));
    setEscolhido(null);
  }

  const estado: Estado = consulta.isError ? 'erro' : consulta.isPending ? 'carregando' : 'pronto';

  let mensagem: MensagemDoCalendario | null = null;
  if (estado === 'erro') {
    mensagem = {
      titulo: 'Não conseguimos carregar suas aulas',
      texto: 'Verifique sua conexão e tente de novo.',
      acao: { rotulo: 'Tentar de novo', aoClicar: () => void consulta.refetch() },
    };
  } else if (estado === 'pronto') {
    const doMes = mensagemDoMes(aulas ?? [], ano, mes);
    if (doMes) {
      const { irPara: atalho } = doMes;
      mensagem = {
        titulo: doMes.titulo,
        texto: doMes.texto,
        acao: atalho && { rotulo: atalho.rotulo, aoClicar: () => irPara(atalho.dia) },
      };
    }
  }

  return (
    <div className="alu-aulas">
      <header className="alu-aulas__cabeca">
        <h1 className="alu-titulo-tela">Aulas</h1>
        <ul className="alu-aulas__legenda" aria-label="Legenda">
          <li>
            <span className="alu-aulas__amostra alu-aulas__amostra--cheia" aria-hidden="true">
              <Check tamanho={14} />
            </span>
            ao vivo
          </li>
          <li>
            <span className="alu-aulas__amostra alu-aulas__amostra--cheia" aria-hidden="true">
              <Play tamanho={14} />
            </span>
            pela gravação
          </li>
          <li>
            <span className="alu-aulas__amostra" aria-hidden="true" />
            não entrou
          </li>
        </ul>
      </header>

      <FaixaDaPresenca
        estado={estado}
        presenca={consulta.data?.presencaPorMes[chaveDoMes(ano, mes)]}
        nomeDoMes={MESES[mes]}
        semAulaNenhuma={(aulas?.length ?? 0) === 0}
      />

      <section className="alu-aulas__calendario" aria-label="Calendário">
        <div className="alu-aulas__cal-topo">
          <button type="button" className="alu-aulas__seta" aria-label="Mês anterior" onClick={() => trocarMes(-1)}>
            <Icone nome="chevron_esquerda" tamanho={18} />
          </button>
          <h2 className="alu-aulas__mes" aria-live="polite">
            {tituloDoMes(ano, mes)}
          </h2>
          <button type="button" className="alu-aulas__seta" aria-label="Próximo mês" onClick={() => trocarMes(1)}>
            <Icone nome="chevron" tamanho={18} />
          </button>
          <span className="alu-aulas__nota-futuro">Só aulas que já aconteceram</span>
          <button type="button" className="alu-tecla alu-tecla--fantasma alu-aulas__hoje" onClick={() => irPara(hoje)}>
            Hoje
          </button>
        </div>

        <div className="alu-aulas__grade-caixa">
          {/* Tabela de verdade com `role="grid"`: é o padrão de grade de datas
              do APG, e a tabela já dá linha, coluna e cabeçalho ao leitor de
              tela sem ARIA reconstruído à mão. */}
          <table
            ref={refGrade}
            // biome-ignore lint/a11y/noNoninteractiveElementToInteractiveRole: falso positivo — ARIA in HTML permite qualquer papel em <table>, e table com role="grid" é o exemplo de grade de datas do APG.
            role="grid"
            aria-label={tituloDoMes(ano, mes)}
            aria-busy={estado === 'carregando'}
            className={`alu-aulas__grade${mensagem ? ' is-apagada' : ''}`}
          >
            <thead>
              <tr>
                {DIAS_DA_SEMANA.map((nome, i) => (
                  <th key={nome} scope="col" abbr={nome} className="alu-aulas__dia-semana">
                    <span className="alu-aulas__so-largo" aria-hidden="true">
                      {INICIAIS_LARGAS[i]}
                    </span>
                    <span className="alu-aulas__so-estreito" aria-hidden="true">
                      {INICIAIS_ESTREITAS[i]}
                    </span>
                    <span className="alu-so-leitor">{nome}</span>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {gradeDoMes(ano, mes).map((semana, linha) => (
                <tr key={semana.find(Boolean) ?? linha}>
                  {semana.map((dia, coluna) =>
                    dia ? (
                      <CelulaDoDia
                        key={dia}
                        dia={dia}
                        aulas={porDia.get(dia) ?? []}
                        hoje={dia === hoje}
                        escolhido={dia === diaEscolhido}
                        onEscolher={setEscolhido}
                        onTecla={(ev) => {
                          if (ev.target !== ev.currentTarget) return;
                          const alvo = diaPelaTecla(dia, ev.key);
                          if (!alvo) return;
                          ev.preventDefault();
                          irPara(alvo, true);
                        }}
                        onAbrir={setAberta}
                      />
                    ) : (
                      // biome-ignore lint/suspicious/noArrayIndexKey: a casa vazia não tem dia, e a posição é a identidade dela.
                      <td key={`vazio-${linha}-${coluna}`} className="alu-aulas__celula is-fora" />
                    ),
                  )}
                </tr>
              ))}
            </tbody>
          </table>

          {mensagem && (
            <div className="alu-aulas__mensagem" role="status">
              <p className="alu-aulas__mensagem-titulo">{mensagem.titulo}</p>
              <p className="alu-vazio">{mensagem.texto}</p>
              {mensagem.acao && (
                <button type="button" className="alu-tecla" onClick={mensagem.acao.aoClicar}>
                  {mensagem.acao.rotulo}
                </button>
              )}
            </div>
          )}
        </div>
      </section>

      {estado === 'pronto' && !mensagem && (
        <ListaDoDia dia={diaEscolhido} hoje={hoje} aulas={porDia.get(diaEscolhido) ?? []} onAbrir={setAberta} />
      )}

      {abertaAgora && <DetalheDaAula aula={abertaAgora} onFechar={() => setAberta(null)} />}
    </div>
  );
}

// ─── A presença ──────────────────────────────────────────────────────────

/**
 * "Sua presença": faixa larga no desktop, cartão que abre no celular. O mesmo
 * DOM nos dois — o resumo do desktop e o botão do celular são irmãos, e o CSS
 * mostra um. A lista por matéria fica sempre visível no desktop.
 *
 * É a presença do MÊS aberto no calendário, e em percentual: o "44 de 161" do
 * ano inteiro não dizia ao aluno como ele foi no mês que está olhando.
 */
function FaixaDaPresenca({
  estado,
  presenca,
  nomeDoMes,
  semAulaNenhuma,
}: {
  estado: Estado;
  /** A conta do mês; ausente quando o mês não teve aula. */
  presenca?: PresencaDoAluno;
  nomeDoMes: string;
  semAulaNenhuma: boolean;
}) {
  const [aberta, setAberta] = useState(false);
  const idDetalhe = useId();

  if (estado === 'carregando') {
    return (
      <section className="alu-aulas__presenca alu-aulas__presenca--esqueleto" aria-label="Sua presença" aria-busy="true">
        <span className="alu-aulas__osso alu-aulas__osso--numero" />
        <span className="alu-aulas__osso" />
      </section>
    );
  }

  const olhoDoMes = `Sua presença em ${nomeDoMes}`;

  if (estado === 'erro' || !presenca || presenca.total === 0) {
    // O mês vai no olho, e não no título: "Sem aulas em dezembro" quebrava em
    // duas linhas na coluna de 236px do desktop.
    let olho = 'Sua presença';
    let titulo: string;
    let texto: string;
    if (estado === 'erro') {
      titulo = 'Indisponível agora';
      texto = 'Sua presença aparece aqui quando o calendário carregar.';
    } else if (semAulaNenhuma) {
      titulo = 'Ainda sem aulas';
      texto = 'A conta começa na sua primeira aula: aulas que você assistiu, ao vivo ou pela gravação aqui, sobre as aulas para as quais foi chamado.';
    } else {
      olho = olhoDoMes;
      titulo = 'Sem aulas';
      texto = presenca?.tiraDuvidas.total
        ? 'Neste mês só houve tira-dúvidas, que ficam fora da conta.'
        : 'A presença do mês aparece aqui quando o mês tiver aula.';
    }
    return (
      <section className="alu-aulas__presenca alu-aulas__presenca--vazia" aria-label={olho}>
        <div className="alu-aulas__presenca-vazia-titulo">
          <span className="alu-olho">{olho}</span>
          <span className="alu-aulas__presenca-titulo">{titulo}</span>
        </div>
        <p className="alu-vazio">{texto}</p>
      </section>
    );
  }

  const { assistiu, entrou, gravacao, total, porMateria, tiraDuvidas } = presenca;
  const olho = olhoDoMes;
  const geral = percentual(assistiu, total);
  const doTiraDuvidas = percentual(tiraDuvidas.assistiu, tiraDuvidas.total);
  // Só quando houve gravação: até lá, "X ao vivo" repetiria o percentual.
  const comoAssistiu = gravacao > 0 ? `${entrou} ao vivo · ${gravacao} pela gravação` : null;

  return (
    <section className="alu-aulas__presenca" aria-label={olho}>
      <div className="alu-aulas__presenca-resumo">
        <span className="alu-olho">{olho}</span>
        <span className="alu-aulas__presenca-numero">
          <span className="alu-magnitude">{geral}%</span>
        </span>
        <span className="alu-aulas__presenca-nota">das aulas</span>
        {comoAssistiu && <span className="alu-aulas__presenca-nota">{comoAssistiu}</span>}
        <span className="alu-aulas__presenca-nota alu-aulas__presenca-nota--menor">
          Tira-dúvidas ficam fora da conta
        </span>
        {tiraDuvidas.total > 0 && (
          <span className="alu-aulas__presenca-nota alu-aulas__presenca-nota--menor">
            Tira-dúvidas: {doTiraDuvidas}% de presença
          </span>
        )}
      </div>

      <button
        type="button"
        className="alu-aulas__presenca-botao"
        aria-expanded={aberta}
        aria-controls={idDetalhe}
        onClick={() => setAberta((a) => !a)}
      >
        <span className="alu-aulas__presenca-botao-texto">
          <span className="alu-olho">{olho}</span>
          <span className="alu-aulas__presenca-linha">{geral}% das aulas</span>
        </span>
        <span className={`alu-aulas__chevron${aberta ? ' is-aberto' : ''}`} aria-hidden="true">
          <Icone nome="chevron_baixo" tamanho={18} />
        </span>
      </button>

      <div id={idDetalhe} className={`alu-aulas__presenca-detalhe${aberta ? ' is-aberta' : ''}`}>
        <p className="alu-aulas__presenca-explica">
          Aulas do mês que você assistiu, ao vivo ou pela gravação aqui, sobre as aulas para as quais foi chamado.
          {comoAssistiu && ` ${comoAssistiu}.`} Tira-dúvidas ficam fora da conta.
        </p>
        <ul className="alu-aulas__materias">
          {porMateria.map((m) => {
            const nome = m.materia ?? 'Outras';
            const parte = percentual(m.assistiu, m.total);
            return (
              <li key={nome} className="alu-aulas__materia" data-materia={corDaMateria(m.materia)}>
                <span className="alu-aulas__materia-nome">
                  <span className="alu-aulas__ponto" aria-hidden="true" />
                  {nome}
                </span>
                <span className="alu-aulas__materia-conta">{parte}%</span>
                <span
                  className="alu-aulas__barra"
                  role="img"
                  aria-label={`${nome}: você assistiu a ${parte}% das aulas de ${nomeDoMes}`}
                  style={{ '--parte': `${parte}%` } as CSSProperties}
                >
                  <span />
                </span>
              </li>
            );
          })}
        </ul>
        {tiraDuvidas.total > 0 && (
          <p className="alu-aulas__presenca-td">
            Tira-dúvidas: {doTiraDuvidas}% de presença.
          </p>
        )}
      </div>
    </section>
  );
}

// ─── O dia na grade ──────────────────────────────────────────────────────

/**
 * Uma célula da grade, com tabindex móvel: só o dia escolhido entra na ordem do
 * Tab, e as setas andam pelos outros (`diaPelaTecla`). Os chips só entram no Tab
 * quando a célula deles é a escolhida — senão um mês com trinta aulas seriam
 * trinta paradas até sair do calendário.
 */
function CelulaDoDia({
  dia,
  aulas,
  hoje,
  escolhido,
  onEscolher,
  onTecla,
  onAbrir,
}: {
  dia: string;
  aulas: AulaAoVivo[];
  hoje: boolean;
  escolhido: boolean;
  onEscolher: (dia: string) => void;
  onTecla: (ev: KeyboardEvent<HTMLTableCellElement>) => void;
  onAbrir: (aula: AulaAoVivo) => void;
}) {
  const quantas = aulas.length;
  const rotulo = `${dataLonga(dia)}${hoje ? ', hoje' : ''}${
    quantas ? `, ${quantas} ${quantas > 1 ? 'aulas' : 'aula'}` : ', sem aula'
  }`;

  return (
    // biome-ignore lint/a11y/useAriaPropsSupportedByRole: falso positivo — dentro de <table role="grid"> o <td> é gridcell, e gridcell aceita aria-selected (APG, grade de datas). O Biome não olha o papel do ancestral.
    <td
      data-dia={dia}
      tabIndex={escolhido ? 0 : -1}
      aria-selected={escolhido}
      aria-label={rotulo}
      className={`alu-aulas__celula${hoje ? ' is-hoje' : ''}`}
      onClick={() => onEscolher(dia)}
      onFocus={(ev) => {
        if (ev.target === ev.currentTarget) onEscolher(dia);
      }}
      onKeyDown={onTecla}
    >
      <div className="alu-aulas__celula-dentro">
        <span className="alu-aulas__numero" aria-hidden="true">
          {partesDaChave(dia).dia}
        </span>

        <div className="alu-aulas__chips">
          {aulas.map((aula) => (
            <button
              key={aula.id}
              type="button"
              className="alu-aulas__chip"
              data-materia={corDaMateria(aula.materia)}
              data-situacao={aula.situacao}
              tabIndex={escolhido ? 0 : -1}
              aria-label={rotuloFalado(aula)}
              onClick={() => onAbrir(aula)}
            >
              <span className="alu-aulas__chip-linha">
                {aula.situacao === 'ao_vivo' && <Check tamanho={14} />}
                {aula.situacao === 'gravacao' && <Play tamanho={14} />}
                <span className="alu-aulas__chip-hora">{horaDaEscola(aula.iniciadaEm)}</span>
              </span>
              <span className="alu-aulas__chip-nome">{nomeDaAula(aula)}</span>
              {aula.materia && TIPO_CURTO[aula.tipo] && (
                <span className="alu-aulas__chip-tipo">{TIPO_CURTO[aula.tipo]}</span>
              )}
            </button>
          ))}
        </div>

        <span className="alu-aulas__marcas" aria-hidden="true">
          {aulas.slice(0, MARCAS_POR_DIA).map((aula) => (
            <span
              key={aula.id}
              className="alu-aulas__marca"
              data-materia={corDaMateria(aula.materia)}
              data-situacao={aula.situacao}
            />
          ))}
        </span>
      </div>
    </td>
  );
}

// ─── A lista do dia (só no celular) ──────────────────────────────────────

function ListaDoDia({
  dia,
  hoje,
  aulas,
  onAbrir,
}: {
  dia: string;
  hoje: string;
  aulas: AulaAoVivo[];
  onAbrir: (aula: AulaAoVivo) => void;
}) {
  return (
    <section className="alu-aulas__dia" aria-live="polite" aria-label="Aulas do dia escolhido">
      <h2 className="alu-aulas__dia-titulo">
        {dataLonga(dia)}
        {dia === hoje && ' · hoje'}
      </h2>

      {aulas.length === 0 ? (
        <p className="alu-aulas__dia-vazio">
          {dia > hoje ? 'Este calendário mostra as aulas que já aconteceram.' : 'Nenhuma aula neste dia.'}
        </p>
      ) : (
        aulas.map((aula) => (
          <article key={aula.id} className="alu-aulas__cartao" data-materia={corDaMateria(aula.materia)}>
            <button
              type="button"
              className="alu-aulas__cartao-botao"
              aria-label={`${rotuloFalado(aula)}. Ver detalhes`}
              onClick={() => onAbrir(aula)}
            >
              <span className="alu-aulas__cartao-texto">
                <span className="alu-aulas__olho-materia">{nomeDaAula(aula)}</span>
                <span className="alu-aulas__cartao-linha">
                  {horaDaEscola(aula.iniciadaEm)} · {TIPO_POR_EXTENSO[aula.tipo]}
                </span>
              </span>
              <Situacao situacao={aula.situacao} tamanho={20} />
            </button>
            {aula.gravacao ? (
              <button type="button" className="alu-aulas__link-gravacao" onClick={() => onAbrir(aula)}>
                <Icone nome="aula" tamanho={16} />
                {aula.situacao === 'nao_assistiu' && aula.gravacao.segundosAssistidos > 0
                  ? 'Continuar a gravação'
                  : 'Assistir gravação'}
              </button>
            ) : (
              aula.situacao === 'nao_assistiu' && <p className="alu-aulas__sem-gravacao">Sem gravação</p>
            )}
          </article>
        ))
      )}
    </section>
  );
}

// ─── O detalhe ───────────────────────────────────────────────────────────

/**
 * Painel à direita no desktop, folha de baixo para cima no celular — a `Folha`
 * da área do aluno já é as duas coisas, com Esc e a volta do foco para o chip
 * que a abriu.
 */
function DetalheDaAula({ aula, onFechar }: { aula: AulaAoVivo; onFechar: () => void }) {
  const nota = notaDaSituacao(aula);

  return (
    <Folha
      aberta
      titulo={nomeDaAula(aula)}
      marca={<span className="alu-aulas__ponto alu-aulas__ponto--grande" data-materia={corDaMateria(aula.materia)} />}
      onFechar={onFechar}
    >
      <div className="alu-aulas__detalhe">
        <h2 className="alu-aulas__detalhe-titulo">{aula.titulo}</h2>

        <dl className="alu-aulas__fatos">
          <dt>Dia</dt>
          <dd>{dataLonga(diaDaEscola(aula.iniciadaEm))}</dd>
          <dt>Horário</dt>
          <dd>{horarioDaAula(aula)}</dd>
          <dt>Tipo</dt>
          <dd>{TIPO_POR_EXTENSO[aula.tipo]}</dd>
        </dl>

        <div className="alu-aulas__situacao-caixa">
          <MarcaDaSituacao situacao={aula.situacao} tamanho={32} />
          <div className="alu-aulas__situacao-texto">
            <strong>{aula.situacao === 'gravacao' ? 'Você assistiu à gravação' : SITUACAO_POR_EXTENSO[aula.situacao]}</strong>
            {nota && <span>{nota}</span>}
          </div>
        </div>

        {aula.gravacao ? (
          <PlayerDaGravacao aula={aula} />
        ) : (
          <p className="alu-aulas__sem-gravacao-caixa">Esta aula não tem gravação publicada.</p>
        )}
      </div>
    </Folha>
  );
}

// ─── Peças ───────────────────────────────────────────────────────────────

function Situacao({ situacao, tamanho }: { situacao: SituacaoDaAula; tamanho: 20 | 32 }) {
  return (
    <span className="alu-aulas__situacao">
      <MarcaDaSituacao situacao={situacao} tamanho={tamanho} />
      {SITUACAO_POR_EXTENSO[situacao]}
    </span>
  );
}

function MarcaDaSituacao({ situacao, tamanho }: { situacao: SituacaoDaAula; tamanho: 20 | 32 }) {
  if (situacao === 'ao_vivo') return <Check tamanho={tamanho} />;
  if (situacao === 'gravacao') return <Play tamanho={tamanho} />;
  return <span className={`alu-aulas__vazado alu-aulas__vazado--${tamanho}`} aria-hidden="true" />;
}

/** A presença pela gravação (docs/50): o mesmo círculo verde do check, com o
 *  play no lugar — verde é "conta", o glifo é "como". */
function Play({ tamanho }: { tamanho: 14 | 20 | 32 }) {
  const lado = { 14: 8, 20: 10, 32: 15 }[tamanho];
  return (
    <span className={`alu-aulas__check alu-aulas__check--${tamanho}`} aria-hidden="true">
      <svg width={lado} height={lado} viewBox="0 0 12 12" fill="currentColor">
        <path d="M3.6 2.2v7.6a.6.6 0 0 0 .9.5l6-3.8a.6.6 0 0 0 0-1L4.5 1.7a.6.6 0 0 0-.9.5z" />
      </svg>
    </span>
  );
}

/** O check da presença ao vivo: círculo verde, em 14, 20 e 32px. O verde é só
 *  da presença — ele e o play da gravação. */
function Check({ tamanho }: { tamanho: 14 | 20 | 32 }) {
  const traco = { 14: 9, 20: 12, 32: 18 }[tamanho];
  return (
    <span className={`alu-aulas__check alu-aulas__check--${tamanho}`} aria-hidden="true">
      <svg width={traco} height={traco} viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth={tamanho === 32 ? 1.9 : 2.4} strokeLinecap="round" strokeLinejoin="round">
        <path d="M2.5 6.3l2.4 2.3 4.6-5" />
      </svg>
    </span>
  );
}
