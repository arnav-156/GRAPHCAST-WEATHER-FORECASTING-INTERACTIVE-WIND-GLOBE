export async function get(url: string): Promise<Response> {
  const r = await fetch(url);
  if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail ?? `${url} returned ${r.status}`);
  return r;
}
