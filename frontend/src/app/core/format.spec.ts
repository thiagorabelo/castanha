import { formatCount, formatNumber, formatVotes } from './format';

describe('counts (D-92, R209)', () => {
  it('writes the votes in the singular, in the plural and with the thousands separator', () => {
    expect(formatVotes(0)).toBe('0 votos');
    expect(formatVotes(1)).toBe('1 voto');
    expect(formatVotes(132)).toBe('132 votos');
    expect(formatVotes(1202)).toBe('1.202 votos');
  });

  it('writes any other count the same way', () => {
    expect(formatCount(1, 'ideia', 'ideias')).toBe('1 ideia');
    expect(formatCount(45, 'ideia', 'ideias')).toBe('45 ideias');
    expect(formatCount(12345, 'ideia', 'ideias')).toBe('12.345 ideias');
  });

  it('writes a number alone', () => {
    expect(formatNumber(999)).toBe('999');
    expect(formatNumber(1202)).toBe('1.202');
  });
});
