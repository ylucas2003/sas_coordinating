// A regra do navegador na gravação assistida (docs/50 §4.1): o que conta, como
// os trechos se juntam, o corte do envio e o que sobrevive à aba. Sem DOM.

import { describe, expect, it } from 'vitest';

import type { Armazem, EstadoDoPlayer, Trecho } from './gravacaoAssistida';
import {
  INTERVALO_DO_ENVIO_MS,
  Rastreio,
  chaveDosPendentes,
  contaAgora,
  faltaParaContar,
  guardarPendentes,
  juntar,
  lerPendentes,
  proximoIntervaloMs,
  somar,
  textoDoProgresso,
} from './gravacaoAssistida';

const TOCANDO: EstadoDoPlayer = {
  tocando: true,
  buscando: false,
  mudo: false,
  volume: 1,
  velocidade: 1,
  visivel: true,
};

/** Toca de `de` a `ate` a passos de 0,25 s, como o `timeupdate`. */
function tocar(r: Rastreio, de: number, ate: number, conta = true) {
  for (let t = de; t <= ate + 1e-9; t += 0.25) r.tique(Math.round(t * 100) / 100, conta);
}

describe('o que conta', () => {
  it('conta tocando, com som, visível e até 2x', () => {
    expect(contaAgora(TOCANDO)).toBe(true);
    expect(contaAgora({ ...TOCANDO, velocidade: 2 })).toBe(true);
  });

  it('não conta pausado, buscando, mudo, sem volume, acima de 2x ou com a aba escondida', () => {
    expect(contaAgora({ ...TOCANDO, tocando: false })).toBe(false);
    expect(contaAgora({ ...TOCANDO, buscando: true })).toBe(false);
    expect(contaAgora({ ...TOCANDO, mudo: true })).toBe(false);
    expect(contaAgora({ ...TOCANDO, volume: 0 })).toBe(false);
    expect(contaAgora({ ...TOCANDO, velocidade: 2.5 })).toBe(false);
    expect(contaAgora({ ...TOCANDO, visivel: false })).toBe(false);
  });
});

describe('juntar e somar', () => {
  it('une o que se sobrepõe e o que se toca, e mantém o buraco', () => {
    expect(juntar([[50, 60], [0, 10], [5, 20], [20, 30], [40, 45]])).toEqual([[0, 30], [40, 45], [50, 60]]);
    expect(somar([[0, 10], [20, 25]])).toBe(15);
  });
});

describe('o rastreio', () => {
  it('estica o trecho enquanto toca e fecha na busca', () => {
    const r = new Rastreio();
    tocar(r, 0, 10);
    r.tique(600, true); // pulou para 10 min
    tocar(r, 600, 605);

    expect(r.retirar()).toEqual([[0, 10], [600, 605]]);
  });

  it('não conta o que tocou mudo, e volta a contar de onde o som voltou', () => {
    const r = new Rastreio();
    tocar(r, 0, 5);
    tocar(r, 5.25, 20, false);
    tocar(r, 20.25, 30);

    expect(r.retirar()).toEqual([[0, 5], [20.25, 30]]);
  });

  it('voltar não conta: o recuo fecha o trecho, e rever não soma', () => {
    const r = new Rastreio();
    tocar(r, 0, 30);
    r.tique(10, true);
    tocar(r, 10, 20);

    expect(r.retirar()).toEqual([[0, 30]]);
    expect(r.segundosVistos()).toBe(30);
  });

  it('o envio corta na posição atual e o trecho seguinte começa no mesmo número', () => {
    const r = new Rastreio();
    tocar(r, 0, 30);
    const primeiro = r.retirar();
    tocar(r, 30.25, 60);
    const segundo = r.retirar();

    expect(primeiro).toEqual([[0, 30]]);
    expect(segundo[0][0]).toBe(30);
    expect(juntar([...primeiro, ...segundo])).toEqual([[0, 60]]);
  });

  it('interromper esquece a posição: a pausa não liga as pontas', () => {
    const r = new Rastreio();
    tocar(r, 0, 10);
    r.interromper();
    r.tique(12, true);
    tocar(r, 12.25, 15);

    expect(r.retirar()).toEqual([[0, 10], [12, 15]]);
  });

  it('o que falhou volta para o próximo envio', () => {
    const r = new Rastreio();
    tocar(r, 0, 30);
    const falhou = r.retirar();
    tocar(r, 30.25, 40);
    r.devolver(falhou);

    expect(r.retirar()).toEqual([[0, 40]]);
  });

  it('retira no máximo o teto da rota, e o resto fica', () => {
    const muitos: Trecho[] = Array.from({ length: 250 }, (_, i) => [i * 10, i * 10 + 1]);
    const r = new Rastreio([], muitos);

    expect(r.retirar()).toHaveLength(200);
    expect(r.retirar()).toHaveLength(50);
    expect(r.temPendente()).toBe(false);
  });

  it('o progresso da tela soma o que o servidor tinha, o enviado e o pendente, sem repetir', () => {
    const r = new Rastreio([[0, 100]]);
    tocar(r, 50, 150);

    expect(r.segundosVistos()).toBe(150);
    r.retirar();
    expect(r.segundosVistos()).toBe(150);
  });
});

describe('o que sobrevive à aba', () => {
  function memoria(): Armazem & { dados: Map<string, string> } {
    const dados = new Map<string, string>();
    return {
      dados,
      getItem: (k) => dados.get(k) ?? null,
      setItem: (k, v) => void dados.set(k, v),
      removeItem: (k) => void dados.delete(k),
    };
  }

  it('guarda por aluno e aula, e apaga quando não sobra nada', () => {
    const armazem = memoria();
    const chave = chaveDosPendentes('aluno-1', 'aula-1');
    guardarPendentes(armazem, chave, [[0, 30]]);

    expect(lerPendentes(armazem, chave)).toEqual([[0, 30]]);
    expect(lerPendentes(armazem, chaveDosPendentes('aluno-2', 'aula-1'))).toEqual([]);
    guardarPendentes(armazem, chave, []);
    expect(armazem.dados.size).toBe(0);
  });

  it('ignora o que não é trecho, em vez de mandar lixo para o servidor', () => {
    const armazem = memoria();
    armazem.setItem('k', JSON.stringify([[0, 10], [5, 'x'], [-1, 3], [8, 2], 'lixo', [20, 30]]));
    expect(lerPendentes(armazem, 'k')).toEqual([[0, 10], [20, 30]]);
    armazem.setItem('k', '{quebrado');
    expect(lerPendentes(armazem, 'k')).toEqual([]);
  });

  it('cota cheia não derruba a medida', () => {
    const armazem: Armazem = {
      getItem: () => null,
      setItem: () => {
        throw new Error('QuotaExceededError');
      },
      removeItem: () => {},
    };
    expect(() => guardarPendentes(armazem, 'k', [[0, 1]])).not.toThrow();
  });
});

describe('o intervalo do envio', () => {
  it('sorteia entre 25 e 35 s', () => {
    expect(proximoIntervaloMs(0)).toBe(INTERVALO_DO_ENVIO_MS.minimo);
    expect(proximoIntervaloMs(1)).toBe(INTERVALO_DO_ENVIO_MS.maximo);
    expect(proximoIntervaloMs(0.5)).toBe(30_000);
  });
});

describe('o texto do progresso', () => {
  const base = { duracao: 5400, limiar: 0.8, jaConta: false };

  it('quanto falta é a mesma conta do servidor, e nunca diz "0 min" antes de contar', () => {
    expect(faltaParaContar(0, 5400, 0.8)).toBe(4320);
    expect(faltaParaContar(4320, 5400, 0.8)).toBe(0);
    expect(textoDoProgresso({ ...base, segundosVistos: 4300 })).toBe(
      'Você viu 71 min de 90 min. Faltam 1 min para contar na sua presença.',
    );
  });

  it('antes do primeiro minuto, não diz nada (pedido de 14/12)', () => {
    expect(textoDoProgresso({ ...base, segundosVistos: 0 })).toBe('');
    expect(textoDoProgresso({ ...base, segundosVistos: 59 })).toBe('');
    expect(textoDoProgresso({ ...base, segundosVistos: 60 })).toBe(
      'Você viu 1 min de 90 min. Faltam 71 min para contar na sua presença.',
    );
  });

  it('quando já conta, não fala em falta', () => {
    expect(textoDoProgresso({ ...base, segundosVistos: 600, jaConta: true })).toBe(
      'Você viu 10 min de 90 min. Esta aula já conta na sua presença.',
    );
  });

  it('sem a duração medida, não inventa número', () => {
    expect(textoDoProgresso({ ...base, duracao: null, segundosVistos: 0 })).toBe(
      'Esta gravação ainda não é medida: por enquanto, assistir a ela aqui não conta na sua presença.',
    );
    expect(textoDoProgresso({ ...base, duracao: null, segundosVistos: 0, jaConta: true })).toBe(
      'Esta aula já conta na sua presença.',
    );
  });
});
