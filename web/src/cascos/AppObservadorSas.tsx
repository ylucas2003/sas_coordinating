// O casco do OBSERVADOR SAS (docs/47 §15), em módulo próprio para virar um
// pedaço próprio do bundle — a mesma razão de `AppCoordenacaoSas.tsx`.
//
// ⚠️ O import a partir do `App.tsx` tem de continuar DINÂMICO (docs/40 §12.1.4).
//
// O observador é o ponto focal de uma escola parceira: vê os alunos das linhas
// DELE na planilha da coordenação, escola por escola, em quatro abas — Painel,
// Alunos, Aulas e Provas — e nada mais (decisão de 11/12/2026). As telas são as
// da coordenação SAS, lendo o recorte da escola (`ObservadorSas/
// recorteDaEscola.tsx`); por isso um casco próprio, e não o da coordenação com
// menos itens: aquele monta Banco, Administração e "Entrar como um aluno", e
// abrir a porta confiando que cada tela se recusa é o erro de docs/38 §1.1. O
// servidor recusa tudo isso também (`tests/test_observador_sas.py`, a
// varredura).

import { useState } from 'react';
import { Navigate, Route, Routes, useNavigate } from 'react-router-dom';

import '../../styles/coordenacao-sas.css';

import { LembreteFotoPerfil } from '../componentes/perfil/LembreteFotoPerfil';
import { Esqueleto } from '../componentes/ui/Esqueleto';
import { caminhoNaEscola } from '../dominio/escolasSas';
import { useEscolasDoObservador } from '../hooks/observadorSas';
import * as sessao from '../servicos/sessao';
import { AlunosDaTurmaSas } from '../telas/CoordenacaoSas/AlunosSas';
import { AulasDaTurmaSas } from '../telas/CoordenacaoSas/AulasSas';
import { FichaDoAlunoSas } from '../telas/CoordenacaoSas/FichaSas';
import { PainelDaTurmaSas } from '../telas/CoordenacaoSas/PainelSas';
import { ProvasDaTurmaSas, SimuladoDaTurmaSas } from '../telas/CoordenacaoSas/ProvasSas';
import { PrimeiroAcessoDoObservador } from '../telas/ObservadorSas/PrimeiroAcesso';
import { RailObservador } from '../telas/ObservadorSas/RailObservador';
import { RecorteDaEscolaSas } from '../telas/ObservadorSas/recorteDaEscola';
import { TopbarObservador } from '../telas/ObservadorSas/TopbarObservador';

export default function AppObservadorSas() {
  // Sem nome é o primeiro acesso: a conta nasce da planilha, só com o e-mail.
  // Na visualização (docs/47 §15.11) a pergunta não aparece: a coordenação não
  // pode gravar o nome dele, e quase todo observador ainda não entrou.
  const [nome, setNome] = useState(sessao.nome());
  if (!nome && !sessao.emVisualizacao()) return <PrimeiroAcessoDoObservador onPronto={setNome} />;
  return <CascoDoObservador />;
}

function CascoDoObservador() {
  const escolas = useEscolasDoObservador();

  if (escolas.isPending) return <Esqueleto />;
  if (escolas.isError || escolas.data.length === 0) {
    return <SemEscola falhou={escolas.isError} tentarDeNovo={() => escolas.refetch()} />;
  }

  const lista = escolas.data;
  const entrada = caminhoNaEscola(lista[0].id, 'painel');
  return (
    <div className="casco">
      <RailObservador escolas={lista} />
      <RecorteDaEscolaSas escolas={lista}>
        <div className="casco__coluna">
          <TopbarObservador escolas={lista} />
          <main className="casco__main">
            <Routes>
              <Route path="/" element={<Navigate to={entrada} replace />} />
              <Route path="/escola/:escola" element={<IrParaOPainel />} />
              <Route path="/escola/:escola/painel" element={<PainelDaTurmaSas />} />
              <Route path="/escola/:escola/alunos" element={<AlunosDaTurmaSas />} />
              <Route path="/escola/:escola/alunos/:aluno" element={<FichaDoAlunoSas />} />
              <Route path="/escola/:escola/aulas" element={<AulasDaTurmaSas />} />
              <Route path="/escola/:escola/provas" element={<ProvasDaTurmaSas />} />
              <Route path="/escola/:escola/provas/:numero" element={<SimuladoDaTurmaSas />} />
              {/* Endereço da coordenação (`/turma-1/...`, `/banco`, link de e-mail)
                  ou desconhecido: cai no Painel da primeira escola dele. */}
              <Route path="*" element={<Navigate to={entrada} replace />} />
            </Routes>
          </main>
        </div>
      </RecorteDaEscolaSas>
      {/* A foto é dele: a coordenação vendo como ele não a troca (o servidor
          recusa a escrita de qualquer jeito). */}
      {!sessao.emVisualizacao() && <LembreteFotoPerfil />}
    </div>
  );
}

/** `/escola/<id>` sozinho: o Painel da escola (o recorte já conferiu que é dele). */
function IrParaOPainel() {
  return <Navigate to="painel" replace />;
}

/**
 * Conta sem aluno nenhum ligado (a carga ainda não rodou para a escola dele, ou
 * a planilha mudou) ou a lista que não carregou. Não monta o casco: quatro abas
 * vazias diriam que a escola não tem aluno.
 */
function SemEscola({ falhou, tentarDeNovo }: { falhou: boolean; tentarDeNovo: () => void }) {
  const navegar = useNavigate();
  const visualizacao = sessao.emVisualizacao();
  function sair() {
    if (visualizacao) {
      sessao.voltarDaVisualizacao();
      return;
    }
    sessao.encerrar();
    navegar('/login', { replace: true });
  }
  return (
    <div className="tela">
      <div className="csas-vazio">
        <p className="csas-vazio__frase">
          {falhou
            ? 'Não deu para carregar as suas escolas agora.'
            : 'Ainda não há aluno ligado à sua conta. Fale com a coordenação SAS.'}
        </p>
        {falhou && (
          <button type="button" className="btn btn--ghost" onClick={tentarDeNovo}>
            Tentar de novo
          </button>
        )}
        <button type="button" className="btn btn--ghost" onClick={sair}>
          {visualizacao ? 'Sair da visualização' : 'Sair'}
        </button>
      </div>
    </div>
  );
}
