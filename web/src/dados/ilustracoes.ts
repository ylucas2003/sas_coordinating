// AS ILUSTRAÇÕES DOS CARDS — moram no S3, não no repositório (14/12/2026).
//
// Ficam no bucket público das imagens do banco de questões, `ita-por-assunto`, em
// `imagens/interface/administracao/`. Não é preguiça de criar outro lugar: `imagens/`
// é a ÚNICA pasta que a política do bucket deixa ler sem assinatura, e esse bucket é
// o ÚNICO host de imagem que a CSP de produção aceita (`img-src` em
// `infra/vps/nginx.conf`). Uma pasta ou um bucket próprios exigiriam mexer nas duas
// coisas — e uma CSP esquecida não dá erro na tela, só some a imagem.
//
// ⚠️ TROCAR UMA IMAGEM É SUBIR COM OUTRO NOME (`contas-2.webp`) e mudar aqui. Os
// arquivos vão com `Cache-Control: public, max-age=604800`: sobrescrever o mesmo nome
// deixaria quem já abriu o hub vendo a antiga por até sete dias. Como gerar, tratar e
// subir: `docs/prompts-ilustracoes-administracao.md`.
//
// ⚠️ É uma dependência da conta da AWS. Em 29/09/2026 a conta caiu e as imagens do
// banco deram 403 até o plano ser trocado. Se acontecer de novo, os cards perdem a
// ilustração mas não o sentido: ela é decorativa (`alt=""`), quem nomeia o destino é
// o texto.

const BASE = 'https://ita-por-assunto.s3.us-east-1.amazonaws.com/imagens/interface/administracao';

/** Uma por card do hub de Administração, mais a do "Entrar como um aluno". */
export const ILUSTRACOES_DA_ADMINISTRACAO = {
  auditoria: `${BASE}/auditoria.webp`,
  aulasGravadas: `${BASE}/aulas-gravadas.webp`,
  cadastroCanvas: `${BASE}/cadastro-canvas.webp`,
  calibracao: `${BASE}/calibracao.webp`,
  cantina: `${BASE}/cantina.webp`,
  captacao: `${BASE}/captacao.webp`,
  conexoesDeIa: `${BASE}/conexoes-de-ia.webp`,
  contas: `${BASE}/contas.webp`,
  entrarComoAluno: `${BASE}/entrar-como-aluno.webp`,
  estudio: `${BASE}/estudio.webp`,
  simulados: `${BASE}/simulados.webp`,
} as const;
