import { Fragment, useEffect, useMemo, useState } from 'react';

import { CabecaDeCampo } from '../../componentes/ui/Campo';
import { useTituloDaTela } from '../../componentes/layout/migalhas';
import { useSimuladosProduzidos } from '../../hooks/consultas';
import {
  agruparPorMateria, chaveDoTopico, dataDeAprovacao, fraseDeOndeCai, numeroDoCaderno, ondeCai,
  partesDoTopico, questaoTemTopico,
} from '../../dominio/simuladosProduzidos';
import type { SimuladoProduzido } from '../../tipos/simuladosProduzidos';
import '../../../styles/simulados-produzidos.css';

// SIMULADOS PRODUZIDOS — o acervo de provas que a coordenação montou e
// aprovou, prontas para aplicar (docs/51). Antes desta tela elas só existiam
// numa pasta de um computador.
//
// Cada simulado é um CADERNO: o número grande, como na capa da prova, e o
// SUMÁRIO das questões com os tópicos de cada uma. O sumário é a peça que
// trabalha: tocar num tópico destaca, em todos os cadernos da tela, as
// questões em que ele cai, e apaga os cadernos que não o têm. É a pergunta que
// a coordenação faz ao escolher o que aplicar — "qual ainda não cobrou
// Óptica?" — respondida sem abrir PDF nenhum.
//
// Só leitura: o que entra, entra pela carga
// (`api/scripts/carregar_simulados_produzidos.py`), decisão de 14/12/2026.
//
// ⚠️ Sem cor de matéria. As `--sas-materia-*` são da aba Aulas do aluno SAS e
// só de lá (papeis.css); na coordenação, cor é papel (brief §Regra mestra). A
// matéria se separa pela seção e pela ordem. O destaque é DADO, que é o papel
// da seleção.

export function SimuladosProduzidos() {
  useTituloDaTela('Simulados produzidos');
  const { data, isLoading, isError, refetch, isFetching } = useSimuladosProduzidos();
  const [destaque, setDestaque] = useState<string | null>(null);

  const simulados = useMemo(() => data?.simulados ?? [], [data]);
  const grupos = useMemo(() => agruparPorMateria(simulados), [simulados]);
  const onde = useMemo(
    () => (destaque ? ondeCai(simulados, destaque) : null),
    [simulados, destaque],
  );

  // Esc desfaz o destaque, de qualquer lugar da tela: é o atalho que quem
  // acabou de olhar a página inteira com um tópico aceso espera.
  useEffect(() => {
    if (!destaque) return;
    const aoTeclar = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setDestaque(null);
    };
    window.addEventListener('keydown', aoTeclar);
    return () => window.removeEventListener('keydown', aoTeclar);
  }, [destaque]);

  const alternar = (chave: string) => setDestaque((atual) => (atual === chave ? null : chave));

  return (
    <div className="tela simprod">
      <CabecaDeCampo titulo="Simulados produzidos" para="/administracao" destino="Administração" />

      <p className="simprod-abertura">
        As provas que a coordenação montou e aprovou, prontas para aplicar. A prova e a resolução
        abrem no navegador; o LaTeX baixa num .zip, com as figuras e o registro de onde veio cada
        questão.
      </p>

      {isLoading && <EsqueletoDoAcervo />}

      {isError && (
        <div className="simprod-falha" role="alert">
          <p>Não consegui carregar os simulados.</p>
          <button
            type="button"
            className="btn btn--ghost"
            onClick={() => refetch()}
            disabled={isFetching}
          >
            {isFetching ? 'Tentando…' : 'Tentar de novo'}
          </button>
        </div>
      )}

      {data && simulados.length === 0 && (
        <p className="simprod-vazio">
          Nenhum simulado carregado ainda. Eles entram pela carga descrita no docs/51, a partir da
          pasta de simulados aprovados.
        </p>
      )}

      {simulados.length > 0 && (
        <>
          <div
            className={`simprod-realce${destaque ? ' simprod-realce--ativo' : ''}`}
            aria-live="polite"
          >
            {destaque && onde ? (
              <>
                <span className="simprod-realce__texto">
                  <span className="simprod-realce__topico">{destaque}</span>
                  <span className="simprod-realce__onde">{fraseDeOndeCai(onde)}</span>
                </span>
                <button
                  type="button"
                  className="simprod-realce__limpar"
                  onClick={() => setDestaque(null)}
                >
                  Limpar destaque
                </button>
              </>
            ) : (
              <span className="simprod-realce__dica">
                Escolha um tópico para ver em que questões ele cai, em todos os simulados.
              </span>
            )}
          </div>

          {grupos.map((grupo) => (
            <section
              key={grupo.materia}
              className="simprod-materia"
              aria-labelledby={`simprod-materia-${grupo.materia}`}
            >
              <h2 className="simprod-materia__titulo" id={`simprod-materia-${grupo.materia}`}>
                {grupo.materia}
                <span className="simprod-materia__conta">
                  {grupo.simulados.length} {grupo.simulados.length === 1 ? 'simulado' : 'simulados'}
                </span>
              </h2>
              <div className="simprod-grade">
                {grupo.simulados.map((s) => (
                  <Caderno key={s.id} simulado={s} destaque={destaque} aoEscolher={alternar} />
                ))}
              </div>
            </section>
          ))}
        </>
      )}
    </div>
  );
}

interface PropsCaderno {
  simulado: SimuladoProduzido;
  destaque: string | null;
  aoEscolher: (chave: string) => void;
}

function Caderno({ simulado: s, destaque, aoEscolher }: PropsCaderno) {
  const numero = numeroDoCaderno(s.numero);
  const nome = `${s.materia} ${numero}`;
  const temOTopico = s.questoes.some((q) => questaoTemTopico(q.topicos, destaque));
  const classe = [
    'simprod-caderno',
    destaque && !temOTopico ? 'simprod-caderno--sem-o-topico' : '',
  ].filter(Boolean).join(' ');

  return (
    <article className={classe} aria-labelledby={`simprod-${s.id}`}>
      <header className="simprod-caderno__capa">
        <h3 className="simprod-caderno__numero" id={`simprod-${s.id}`}>
          <span className="simprod-so-leitor">{s.materia} </span>
          {numero}
        </h3>
        <div className="simprod-caderno__ficha">
          <span className="simprod-caderno__topo">
            <span className="simprod-caderno__olho">
              {s.vestibular} · {s.fase}ª fase
            </span>
            {s.nivel === 'dificil' && <span className="simprod-caderno__marca">Difícil</span>}
          </span>
          <span className="simprod-caderno__meta">
            Base {s.baseEstatistica} · aprovado em {dataDeAprovacao(s.aprovadoEm)}
          </span>
        </div>
      </header>

      <ol className="simprod-sumario" aria-label={`Tópicos das questões de ${nome}`}>
        {s.questoes.map((q) => {
          const acesa = questaoTemTopico(q.topicos, destaque);
          return (
            <li
              key={q.numero}
              className={`simprod-questao${acesa ? ' simprod-questao--acesa' : ''}`}
            >
              <span className="simprod-questao__numero">
                <span className="simprod-so-leitor">Questão </span>
                {q.numero}
              </span>
              <span className="simprod-questao__topicos">
                {q.topicos.map((topico, i) => {
                  const { principal, detalhe } = partesDoTopico(topico);
                  const chave = chaveDoTopico(topico);
                  return (
                    <Fragment key={topico}>
                      {/* O ponto fica FORA do botão e escondido do leitor de
                          tela: como `::before` ele entrava no nome do botão, e
                          o leitor anunciava "· Trigonometria". */}
                      {i > 0 && <span className="simprod-separador" aria-hidden="true">·</span>}
                      <button
                        type="button"
                        className="simprod-topico"
                        aria-pressed={destaque === chave}
                        onClick={() => aoEscolher(chave)}
                      >
                        {principal}
                        {detalhe && <span className="simprod-topico__detalhe"> ({detalhe})</span>}
                      </button>
                    </Fragment>
                  );
                })}
              </span>
            </li>
          );
        })}
      </ol>

      <div className="simprod-caderno__acoes">
        <a
          className="btn btn--ghost simprod-abrir"
          href={s.links.prova}
          target="_blank"
          rel="noopener noreferrer"
        >
          Abrir prova<span className="simprod-so-leitor"> de {nome}, em nova aba</span>
          <IconeNovaAba />
        </a>
        <a
          className="btn btn--ghost simprod-abrir"
          href={s.links.resolucao}
          target="_blank"
          rel="noopener noreferrer"
        >
          Abrir resolução<span className="simprod-so-leitor"> de {nome}, em nova aba</span>
          <IconeNovaAba />
        </a>
        <a className="simprod-latex" href={s.links.fonteLatex} download>
          Baixar LaTeX<span className="simprod-so-leitor"> de {nome}</span>
          <span className="simprod-latex__extensao">.zip</span>
        </a>
      </div>
    </article>
  );
}

function IconeNovaAba() {
  return (
    <svg className="simprod-abrir__icone" width="13" height="13" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"
      aria-hidden="true">
      <path d="M14 5h5v5" />
      <path d="M19 5l-8 8" />
      <path d="M17 14v4a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1h4" />
    </svg>
  );
}

/** O esqueleto reserva a forma de dois cadernos: a tela não pula quando a lista chega. */
function EsqueletoDoAcervo() {
  return (
    <div className="simprod-grade" aria-hidden="true">
      {[0, 1].map((i) => (
        <div key={i} className="simprod-caderno simprod-caderno--esqueleto">
          <span className="simprod-esqueleto simprod-esqueleto--numero" />
          <span className="simprod-esqueleto simprod-esqueleto--linha" />
          <span className="simprod-esqueleto simprod-esqueleto--linha" />
          <span className="simprod-esqueleto simprod-esqueleto--linha" />
        </div>
      ))}
    </div>
  );
}
