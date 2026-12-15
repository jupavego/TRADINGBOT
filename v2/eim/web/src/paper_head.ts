/** Cabecera del bróker simulado: servicio en vivo por marco y cuenta (los perfiles se eligen en la
 * leyenda de «Capital por perfil», `paper_eqleg`). */
import { dur, esc, hm, nf, pct, usd, utc } from './paper_fmt'
import type { Job, PaperSummary, ProfileView } from './paper_types'
import { lensNote, official, officialBlock, viewTag } from './paper_official'

const TF_MS: Record<string, number> = { '15m': 900_000, '1h': 3_600_000, '4h': 14_400_000 }
const STALE_MS = 3 * 60_000      // sin ciclo en 3 min = el servicio no está corriendo

/** Franja «en vivo»: cuándo corrió el último ciclo y última/próxima decisión de cada marco. */
export function liveStrip(v: PaperSummary, now = Date.now()): string {
  const last = v.live.last_tick, started = v.live.started
  const state = last === null ? (started ? 'starting' : 'off') : now - last > STALE_MS ? 'stale' : 'up'
  const label = state === 'up' ? `Servicio en vivo · último ciclo hace ${dur(now - last!)}`
    : state === 'stale' ? `Servicio detenido o atrasado · último ciclo hace ${dur(now - last!)}`
      : state === 'starting' ? `Servicio en vivo arrancando · poniéndose al día desde hace ${dur(now - started!)}`
        : 'Servicio en vivo apagado en esta API (EIM_PAPER=0 o sin fuente real)'
  const tfs = (v.timeframes ?? []).map((tf) => {
    const c = v.coverage.timeframes?.[tf]
    const to = c?.to ?? null
    const next = to === null ? null : to + (TF_MS[tf] ?? 0)
    return `<span class="pp-tf"><b>${tf}</b> ${c?.contexts ?? 0} velas · ${c?.origins?.vivo ?? 0} en vivo` +
      (to === null ? '' : ` · última ${hm(to)} COT · próxima ${next! + (TF_MS[tf] ?? 0) <= now ? 'atrasada (poniéndose al día)' : next! <= now ? 'en análisis' : `${hm(next!)} COT`}`) + '</span>'
  }).join('')
  const err = v.live.error ? ` <span class="down">· ${esc(v.live.error)}</span>` : ''
  return `<span class="pp-live-dot" data-state="${state}"><i></i>${label}${err}</span>${tfs}${viewNote(v, now)}`
}

/** Antigüedad de la vista: con la puesta al día automática en curso las cifras pueden ir unos
 * minutos atrasadas. */
function viewNote(v: PaperSummary, now: number): string {
  const s = v.view
  if (!s) return ''
  const age = `cifras calculadas hace ${dur(now - s.computed)}`
  const why = s.refreshing ? 'recalculando con los datos nuevos'
    : v.job.state === 'corriendo' ? 'con la puesta al día en curso se rehacen cada 10 min' : 'se rehacen en la próxima carga'
  const err = s.error ? ` · error al recalcular: ${esc(s.error)}` : ''
  return s.stale || err ? `<span class="pp-tf"><span class="warn">${age} · ${why}${err}</span></span>` : `<span class="pp-tf">${age}</span>`
}

export function covText(v: PaperSummary): string {
  const c = v.coverage
  return c.contexts
    ? `${c.contexts} velas analizadas (${c.origins.vivo ?? 0} en vivo · ${c.origins.backtest ?? 0} reconstruidas${v.live_first ? ', solo como opinión inicial del aprendizaje' : ''}) · ${utc(c.from!)} → ${utc(c.to!)} COT`
    : 'sin velas analizadas todavía: el servicio en vivo las analiza al cerrar cada vela'
}

export function jobHtml(j: Job): string {
  if (j.state === 'corriendo') {
    return `poniéndose al día <progress max="${j.total || 1}" value="${j.done}"></progress> ${j.done}/${j.total || '…'} velas${j.tf ? ` · ${j.tf}` : ''}`
  }
  if (j.state === 'error') return `<span class="down">error: ${esc(j.error)}</span>`
  return j.state === 'terminado' && j.saved ? `<span class="muted">última puesta al día: +${j.saved} velas</span>` : ''
}

/** Cuenta del perfil: la vista del bróker con su lente declarada y, al lado, la oficial (T210). */
export function acctHtml(p: ProfileView, v?: PaperSummary): string {
  const row = (k: string, v: string, cls = ''): string => `<div><span>${k}</span><b class="num ${cls}">${v}</b></div>`
  const t = (x: number): string => (x > 0 ? 'up' : x < 0 ? 'down' : '')
  const dd = p.dd ?? { pct: p.max_dd_pct, base: 'equity', from: null, to: null }
  const win = dd.from && dd.to ? ` · ${utc(dd.from)} → ${utc(dd.to)} COT` : ''
  return `<h4 class="sh">Cuenta · ${esc(p.name)}${v ? viewTag(v) : ''}</h4>${v ? lensNote(v) : ''}<div class="pp-kv">` +
    row('Capital (equity = saldo + flotante)', `${nf(p.equity)} USDT`) +
    row('Saldo realizado (balance)', `${nf(p.balance)} USDT`) +
    row('PnL no realizado (instantánea)', `${usd(p.upnl)} USDT`, t(p.upnl)) +
    `<div><span title="Con el último precio del flujo en vivo; no entra en la instantánea ni en el capital de arriba">PnL no realizado en vivo</span><b class="num ${t(p.upnl)}" data-x="upnl-live">${usd(p.upnl)} USDT</b></div>` +
    row('PnL realizado', `${usd(p.realized)} USDT`, t(p.realized)) +
    row('Rentabilidad (sobre equity)', pct(p.return_pct), t(p.return_pct)) +
    row(`Drawdown máx. (${esc(dd.base)})`, pct(-dd.pct)) +
    row('Margen en uso', `${nf(p.margin_used)} USDT`) + row('Margen reservado (órdenes)', `${nf(p.reserved)} USDT`) +
    row('Disponible', `${nf(p.available)} USDT`) + row('Capital inicial', `${nf(p.initial)} USDT`) +
    row('Estado', p.exhausted ? `agotada desde ${utc(p.exhausted_t ?? 0)} COT` : 'operando',
      p.exhausted ? 'down' : '') +
    row('Comisiones · desliz.', `${nf(p.fees)} · ${nf(p.slip)}`) + row('Funding pagado (− cobrado)', `${usd(p.funding)} USDT`) +
    row('Mejor / peor', `${p.best === null ? '—' : usd(p.best)} / ${p.worst === null ? '—' : usd(p.worst)}`) +
    `</div><p class="muted pp-note">${esc(p.description)}</p>` +
    `<p class="muted pp-note">Margen aislado: ninguna posición pierde más que su margen (si el precio atraviesa la liquidación, se pierde entero) y el capital no puede quedar negativo. ` +
    `La rentabilidad y el drawdown se miden sobre la curva de <b>capital (equity)</b>${win}; «Saldo realizado» es solo lo cerrado. ` +
    `Con el capital realizado por debajo de ${nf(p.min_equity ?? 0)} USDT la cuenta queda <b>agotada</b>: deja de abrir y no se recarga.</p>` +
    (v ? officialBlock(official(v, p.id), p.name, v.accounting) : '')
}
