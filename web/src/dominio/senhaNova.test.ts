import { describe, expect, it } from 'vitest';

import {
  AVISO_SENHA_REDEFINIDA,
  ESPERA_PARA_PEDIR_DE_NOVO_S,
  MINIMO_DE_CARACTERES,
  avisoDoEstado,
  codigoNoFormato,
  fichaDoFragmento,
  fraseDaFalha,
  fraseDaRegra,
  segundosParaPedirDeNovo,
  senhaCurta,
} from './senhaNova';

describe('senhaCurta', () => {
  it('usa o piso do servidor, contando sem os espaços das pontas', () => {
    expect(MINIMO_DE_CARACTERES).toBe(12);
    expect(senhaCurta('a'.repeat(11))).toBe(true);
    expect(senhaCurta('a'.repeat(12))).toBe(false);
    expect(senhaCurta(`  ${'a'.repeat(11)}  `)).toBe(true);
  });
});

describe('fraseDaRegra', () => {
  it('sem texto, só a regra', () => {
    expect(fraseDaRegra('')).toBe('Pelo menos 12 caracteres. Não pode conter o e-mail da conta.');
  });

  it('com texto, o contador do que já foi digitado', () => {
    expect(fraseDaRegra('abcde')).toBe('Pelo menos 12 caracteres · 5. Não pode conter o e-mail da conta.');
  });
});

describe('fichaDoFragmento', () => {
  const ficha = 'Zb3_kQ-9xY2mN8pL4rT6vW1sA5dF7gH0jK';

  it('lê a ficha do fragmento, com ou sem a cerquilha', () => {
    expect(fichaDoFragmento(`#ficha=${ficha}`)).toBe(ficha);
    expect(fichaDoFragmento(`ficha=${ficha}`)).toBe(ficha);
  });

  it('sem ficha, ou vazia, não há ficha', () => {
    expect(fichaDoFragmento('')).toBeNull();
    expect(fichaDoFragmento('#')).toBeNull();
    expect(fichaDoFragmento('#ficha=')).toBeNull();
    expect(fichaDoFragmento('#outra=coisa')).toBeNull();
  });

  it('recusa o que não é token_urlsafe: link colado pela metade ou adulterado', () => {
    expect(fichaDoFragmento('#ficha=curta')).toBeNull();
    expect(fichaDoFragmento(`#ficha=${ficha}<script>`)).toBeNull();
    expect(fichaDoFragmento(`#ficha=${ficha}%20`)).toBe(ficha);
  });
});

describe('codigoNoFormato', () => {
  it('aceita os seis dígitos com os separadores de quem copia do e-mail', () => {
    expect(codigoNoFormato('123456')).toBe('123456');
    expect(codigoNoFormato('123 456')).toBe('123456');
    expect(codigoNoFormato('123-456')).toBe('123456');
    expect(codigoNoFormato(' 12.34.56 ')).toBe('123456');
  });

  it('zero à esquerda é código', () => {
    expect(codigoNoFormato('004217')).toBe('004217');
  });

  it('recusa o que não tem seis dígitos', () => {
    expect(codigoNoFormato('12345')).toBeNull();
    expect(codigoNoFormato('1234567')).toBeNull();
    expect(codigoNoFormato('12a456')).toBeNull();
    expect(codigoNoFormato('')).toBeNull();
  });
});

describe('segundosParaPedirDeNovo', () => {
  it('sem pedido anterior, já pode', () => {
    expect(segundosParaPedirDeNovo(null, 1_000)).toBe(0);
  });

  it('conta para baixo a partir do envio, e para em zero', () => {
    const enviado = 1_000_000;
    expect(segundosParaPedirDeNovo(enviado, enviado)).toBe(ESPERA_PARA_PEDIR_DE_NOVO_S);
    expect(segundosParaPedirDeNovo(enviado, enviado + 15_400)).toBe(45);
    expect(segundosParaPedirDeNovo(enviado, enviado + 60_000)).toBe(0);
    expect(segundosParaPedirDeNovo(enviado, enviado + 600_000)).toBe(0);
  });
});

describe('fraseDaFalha', () => {
  it('a frase do servidor passa', () => {
    expect(fraseDaFalha('A senha atual não confere.', 'padrão')).toBe('A senha atual não confere.');
  });

  it('o 422 de validação do pydantic, cujo detail é lista, vira o padrão', () => {
    expect(fraseDaFalha('[object Object]', 'padrão')).toBe('padrão');
  });

  it('a mensagem crua do transporte vira o padrão', () => {
    expect(fraseDaFalha('POST /auth/redefinir → 500', 'padrão')).toBe('padrão');
    expect(fraseDaFalha('', 'padrão')).toBe('padrão');
    expect(fraseDaFalha(undefined, 'padrão')).toBe('padrão');
  });
});

describe('avisoDoEstado', () => {
  it('reconhece o aviso de senha redefinida', () => {
    expect(avisoDoEstado({ aviso: AVISO_SENHA_REDEFINIDA })).toBe(AVISO_SENHA_REDEFINIDA);
  });

  it('ignora estado ausente ou aviso desconhecido', () => {
    expect(avisoDoEstado(null)).toBeNull();
    expect(avisoDoEstado(undefined)).toBeNull();
    expect(avisoDoEstado('texto')).toBeNull();
    expect(avisoDoEstado({ aviso: 'Qualquer coisa que alguém injetou' })).toBeNull();
  });
});
