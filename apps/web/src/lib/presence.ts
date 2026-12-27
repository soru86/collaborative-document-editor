/** Copy for the editor presence bar. Empty when nobody else is here. */

export function presenceLabel(names: string[]): string {
  const unique = [...new Set(names.filter((name) => name.trim().length > 0))];
  if (unique.length === 0) {
    return "";
  }
  if (unique.length === 1) {
    return `${unique[0]} is here`;
  }
  if (unique.length === 2) {
    return `${unique[0]} and ${unique[1]} are here`;
  }
  return `${unique[0]} and ${unique.length - 1} others are here`;
}
