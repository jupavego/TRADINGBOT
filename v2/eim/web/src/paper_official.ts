/** La cifra oficial de cada perfil al lado de la vista del bróker (T210).
 *
 * Las fichas por perfil y la curva «Capital por perfil» salen de la vista recalculada (la lente
 * «Todo lo calculado» de T195); el universo oficial es el libro fijo (T144). Antes las fichas no
 * decían de cuál eran y daban −5 057 USDT donde el oficial daba −2 585 (agresivo −34,5 % frente a
 * −17,0 %). Aquí no se crea una tercera contabilidad: cada cifra dice su lente y la oficial va al
 * lado, con su potencia (dmd) y la partición topes completos / el resto. */
import { esc, nf, pct, pct0, usd } from './paper_fmt'
import type { Accounting, OfficialProfile, PaperSummary } from './paper_types'

const r3 = (x: number | null | undefined, d = 3): string => (x === null || x === undefined ? '—' : `${x > 0 ? '+' : x < 0 ? '−' : ''}${nf(Math.abs(x), d)}`)
const pm = (x: number | null | undefined): string => (x === null || x === undefined ? '—' : `±${nf(x, 3)}`)

/** El perfil en el universo oficial, si la API lo trae. */
export function official(v: PaperSummary, id: string): OfficialProfile | undefined {
  return v.accounting?.ok === false ? undefined : v.accounting?.by_profile?.[id]
}

/** Etiqueta de lente para las cifras de la vista (con su definición al pasar el cursor). */
export function viewTag(v: PaperSummary): string {
  const t = v.balance_lens?.labels?.todo ?? 'Vista recalculada del bróker: no es cifra de resultado.'
  return ` <small class="pp-lens" title="${esc(t)}">vista</small>`
}

/** Nota que declara la lente de las fichas y la curva (viene de la API: `balance_lens.profiles_note`). */
export function lensNote(v: PaperSummary): string {
  const n = v.balance_lens?.profiles_note
  return n ? `<p class="muted pp-note pp-lens-note">${esc(n)}</p>` : ''
}

/** «n · USDT» de los topes completos y del resto. */
export function splitText(o: OfficialProfile | undefined): [string, string] {
  const s = o?.split
  if (!s) return ['—', '—']
  return [`${s.stops.n} · ${usd(s.stops.pnl_usdt, 0)} USDT`, `${s.rest.n} · ${usd(s.rest.pnl_usdt, 0)} USDT`]
}

/** E[R] oficial con su dmd y su lectura frente a 0. */
export function erText(o: OfficialProfile | undefined): string {
  if (!o || o.mean_r === null) return '—'
  return `${r3(o.mean_r)} R <small class="muted" title="${esc(o.verdict ?? '')}">dmd ${pm(o.mde_r)}</small>`
}

/** Bloque «Oficial · T144» de la cuenta del perfil. */
export function officialBlock(o: OfficialProfile | undefined, name: string, a: Accounting | null | undefined): string {
  if (!o) {
    return `<h4 class="sh">Oficial · T144 · ${esc(name)}</h4><p class="muted pp-note">` +
      `${a?.ok === false ? `Libro fijo no disponible: ${esc(a.error ?? '')}` : 'Sin operaciones de este perfil en el universo oficial.'}</p>`
  }
  const row = (k: string, val: string, cls = '', title = ''): string =>
    `<div${title ? ` title="${esc(title)}"` : ''}><span>${k}</span><b class="num ${cls}">${val}</b></div>`
  const t = (x: number | null | undefined): string => (!x ? '' : x > 0 ? 'up' : 'down')
  const [st, rest] = splitText(o)
  return `<h4 class="sh">Oficial · T144 · ${esc(name)}</h4><div class="pp-kv">` +
    row('PnL realizado (oficial)', `${usd(o.pnl_usdt)} USDT`, t(o.pnl_usdt)) +
    row('Rentabilidad (sobre capital inicial)', pct(o.return_pct ?? null), t(o.return_pct), o.return_base ?? '') +
    row('Drawdown máx. (curva oficial)', o.dd?.pct === null || o.dd?.pct === undefined ? '—' : pct(-o.dd.pct), '', o.dd?.base ?? '') +
    row('Operaciones que cuentan', nf(o.n, 0)) +
    row('E[R] por operación', erText(o), t(o.mean_r), o.verdict ?? '') +
    row('Topes completos (n · USDT)', st, 'down', o.split?.definition ?? '') +
    row('El resto (n · USDT)', rest) +
    `</div><p class="muted pp-note">${esc(o.verdict ?? '')}. Libro fijo de los perfiles, sin <code>retro</code>; ` +
    'la cuenta de arriba es la vista recalculada del bróker.</p>'
}

/** Línea corta para la leyenda de la curva: la oficial al lado de la vista. */
export function legendOfficial(o: OfficialProfile | undefined): string {
  if (!o) return '<span title="Universo oficial (T144)">oficial: sin operaciones</span>'
  return `<span title="Universo oficial (T144): libro fijo, sin retro · ${esc(o.verdict ?? '')}">oficial ${usd(o.pnl_usdt, 0)} USDT · ${pct(o.return_pct ?? null)}</span>` +
    ` · <span title="${esc(o.dd?.base ?? '')}">DD oficial ${pct0(o.dd?.pct ?? null)}</span>` +
    ` · <span title="${esc(o.split?.definition ?? '')}">topes ${o.split?.stops.n ?? 0}</span>`
}

/** «Una apuesta, no cuatro»: el lado y la correlación diaria entre perfiles (T210). */
export function oneBetNote(a: Accounting | null | undefined): string {
  const s = a?.sides, c = a?.daily_corr
  if (!s || !s.n) return ''
  const corr = c && c.mean_rho !== null && c.n_eff !== null
    ? ` · correlación media de los resultados diarios ρ̄ ${r3(c.mean_rho, 2)} entre ${c.eligible.map(esc).join(', ')} ` +
      `(${c.n_days} días): ≈ ${nf(c.n_eff, 1)} muestras independientes de ${c.eligible.length}`
    : ''
  return `<span title="${esc(c?.note ?? '')}"><b>Una apuesta, no cuatro:</b> ${nf(s.short, 0)} de ${nf(s.n, 0)} operaciones oficiales son cortas (${pct0(s.short_share)})${corr}.</span>`
}
