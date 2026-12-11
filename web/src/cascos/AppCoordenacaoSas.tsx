// O casco da COORDENAÇÃO SAS (docs/47 §5.4), em módulo próprio para virar um
// pedaço próprio do bundle — a mesma razão de `AppCoordenacao.tsx`.
//
// ⚠️ O import a partir do `App.tsx` tem de continuar DINÂMICO (docs/40 §12.1.4).
//
// Por que um casco à parte, e não o da coordenação do Ari de Sá com um filtro:
// aquele monta 24 telas que leem a SÉRIE do endereço e consultam os alunos do
// Ari de Sá — montá-lo para o SAS seria abrir a porta e confiar que cada tela se
// recusa. Aqui só existe o que o SAS tem. O visual é o mesmo porque as classes
// são as mesmas (`casco.css`); quando o bloco virar entidade (docs/47 §9.4), os
// dois cascos se fundem.

import { lazy, Suspense } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';

import '../../styles/coordenacao-sas.css';

import { Esqueleto } from '../componentes/ui/Esqueleto';
import { caminhoNaTurma, ENTRADA_SAS, TURMAS_SAS } from '../dominio/turmasSas';
import { AlunosDaTurmaSas } from '../telas/CoordenacaoSas/AlunosSas';
import { AulasDaTurmaSas } from '../telas/CoordenacaoSas/AulasSas';
import { FichaDoAlunoSas } from '../telas/CoordenacaoSas/FichaSas';
import { PainelDaTurmaSas } from '../telas/CoordenacaoSas/PainelSas';
import { ProvasDaTurmaSas, SimuladoDaTurmaSas } from '../telas/CoordenacaoSas/ProvasSas';
import { RailSas } from '../telas/CoordenacaoSas/RailSas';
import { RecorteDaTurmaSas } from '../telas/CoordenacaoSas/recorte';
import { AdministracaoSas, SeletorDeTurmaSas } from '../telas/CoordenacaoSas/TelasDaTurmaSas';
import { TopbarSas } from '../telas/CoordenacaoSas/TopbarSas';
import { EntrarComoAluno } from '../telas/EntrarComoAluno/EntrarComoAluno';
import { EntrarComoObservador } from '../telas/EntrarComoObservador/EntrarComoObservador';

/**
 * O Banco é o MESMO da coordenação do Ari de Sá (docs/47 §1) e entra pelo mesmo
 * `lazy()`, que leva o KaTeX junto só para quem abre. Ele não mostra dado de
 * aluno: questão, estatística de vestibular e as listas de quem está logado.
 */
const Banco = lazy(() =>
  import('../telas/Banco/Banco').then((m) => ({ default: m.Banco })));

export default function AppCoordenacaoSas() {
  return (
    <div className="casco">
      <RailSas />
      <div className="casco__coluna">
        <TopbarSas />
        <main className="casco__main">
          {/* As telas da turma leem o recorte, e não o endereço: são as mesmas do
              observador SAS (docs/47 §15), que monta o recorte da escola. */}
          <RecorteDaTurmaSas Seletor={SeletorDeTurmaSas}>
          <Routes>
            {/* A entrada é o Painel da Turma 1: desde a frequência e os simulados
                (docs/47 §14) ele diz quem merece atenção antes do primeiro clique. */}
            <Route path="/" element={<Navigate to={ENTRADA_SAS} replace />} />
            {TURMAS_SAS.map((turma) => [
              <Route
                key={`${turma}-raiz`}
                path={`/turma-${turma}`}
                element={<Navigate to={caminhoNaTurma(turma, 'painel')} replace />}
              />,
              <Route key={`${turma}-painel`} path={caminhoNaTurma(turma, 'painel')} element={<PainelDaTurmaSas />} />,
              <Route key={`${turma}-alunos`} path={caminhoNaTurma(turma, 'alunos')} element={<AlunosDaTurmaSas />} />,
              <Route
                key={`${turma}-ficha`}
                path={`${caminhoNaTurma(turma, 'alunos')}/:aluno`}
                element={<FichaDoAlunoSas />}
              />,
              <Route key={`${turma}-aulas`} path={caminhoNaTurma(turma, 'aulas')} element={<AulasDaTurmaSas />} />,
              <Route key={`${turma}-provas`} path={caminhoNaTurma(turma, 'provas')} element={<ProvasDaTurmaSas />} />,
              <Route
                key={`${turma}-simulado`}
                path={`${caminhoNaTurma(turma, 'provas')}/:numero`}
                element={<SimuladoDaTurmaSas />}
              />,
            ])}
            <Route
              path="/banco/*"
              element={
                <Suspense fallback={<Esqueleto />}>
                  <Banco perfil="coordenacao" />
                </Suspense>
              }
            />
            <Route path="/administracao" element={<AdministracaoSas />} />
            {/* A MESMA tela do Ari de Sá: o servidor devolve só alunos SAS (docs/49). */}
            <Route path="/administracao/entrar-como-aluno" element={<EntrarComoAluno />} />
            {/* Só aqui: o observador só existe no SAS (docs/47 §15.11). */}
            <Route path="/administracao/entrar-como-observador" element={<EntrarComoObservador />} />
            {/* Endereço do Ari de Sá (`/painel`, `/alunos/:id`, link de e-mail) ou
                desconhecido: cai na lista do SAS, nunca numa tela de lá. */}
            <Route path="*" element={<Navigate to={ENTRADA_SAS} replace />} />
          </Routes>
          </RecorteDaTurmaSas>
        </main>
      </div>
    </div>
  );
}
