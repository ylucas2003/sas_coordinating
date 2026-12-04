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
import { RailSas } from '../telas/CoordenacaoSas/RailSas';
import {
  AdministracaoSas,
  AlunosDaTurmaSas,
  PainelDaTurmaSas,
  ProvasDaTurmaSas,
} from '../telas/CoordenacaoSas/TelasDaTurmaSas';
import { TopbarSas } from '../telas/CoordenacaoSas/TopbarSas';
import { EntrarComoAluno } from '../telas/EntrarComoAluno/EntrarComoAluno';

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
          <Routes>
            {/* A entrada é a lista, a única aba com dado hoje — e não o Painel,
                que estaria vazio no primeiro clique do dia. */}
            <Route path="/" element={<Navigate to={ENTRADA_SAS} replace />} />
            {TURMAS_SAS.map((turma) => [
              <Route
                key={`${turma}-raiz`}
                path={`/turma-${turma}`}
                element={<Navigate to={caminhoNaTurma(turma, 'alunos')} replace />}
              />,
              <Route key={`${turma}-painel`} path={caminhoNaTurma(turma, 'painel')} element={<PainelDaTurmaSas />} />,
              <Route key={`${turma}-alunos`} path={caminhoNaTurma(turma, 'alunos')} element={<AlunosDaTurmaSas />} />,
              <Route key={`${turma}-provas`} path={caminhoNaTurma(turma, 'provas')} element={<ProvasDaTurmaSas />} />,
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
            {/* Endereço do Ari de Sá (`/painel`, `/alunos/:id`, link de e-mail) ou
                desconhecido: cai na lista do SAS, nunca numa tela de lá. */}
            <Route path="*" element={<Navigate to={ENTRADA_SAS} replace />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}
