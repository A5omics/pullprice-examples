export interface Product {
  id: string
  tcgplayerProductId: number
  game: string
  name: string
  printing: string | null
}
export interface Quote extends Product {
  setCode: string
  collectorNumber: string | null
  asOf: string | null
  basis: string | null
  status: string
  price: number | null
  sourcePrice: number | null
}
export interface HistoryPoint {
  date: string
  observed: boolean
  avg: number | null
  min: number | null
}
export interface History extends Product {
  setName: string | null
  history: HistoryPoint[]
  market: { price: number | null; currency: 'USD'; asOf: string | null; printing: string | null; basis: string | null }
}
export interface Batch<T> {
  data: T[]
  missing: number[]
  currency: 'USD'
  source: 'tcgcsv_tcgplayer'
}
export interface Quotes extends Batch<Quote> {
  marketOnly: true
  maxAgeDays: 7
  total: number
  quoted: number
}
export interface Histories extends Batch<History> {
  /** Effective window after plan limits. Check observed points separately. */
  days: number
  lane: 'raw'
}
export interface PullPrice {
  quotes(ids: readonly number[], options?: {signal?: AbortSignal}): Promise<Quotes>
  history(ids: readonly number[], options?: {days?: number; signal?: AbortSignal}): Promise<Histories>
}
export function pullprice(key?: string): PullPrice
