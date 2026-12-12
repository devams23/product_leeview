/** Splits one command line into the pieces a wrapped line may break between: words, with each flag
 * kept together with the value after it ("-p 127.0.0.1:8000:8000"). Joined with spaces they give the line back. */
export function groups(line: string): string[] {
  const words = line.split(" ").filter(Boolean);
  const out: string[] = [];
  for (let i = 0; i < words.length; i++) {
    const next = words[i + 1];
    if (words[i].startsWith("-") && next !== undefined && !next.startsWith("-")) {
      out.push(`${words[i]} ${next}`);
      i++;
    } else {
      out.push(words[i]);
    }
  }
  return out;
}
