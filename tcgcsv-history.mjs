// Node 20+. No network unless --selected and a valid selection are supplied.
import {readFile} from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
import {joinSelected} from './join.mjs'

const local = path => readFile(new URL(path, import.meta.url),'utf8')

// This fixture has a fixed, unquoted schema. User catalogs are JSON only.
async function sample() {
  const cards = JSON.parse(await local('dodrio.json'))
  const rows = JSON.parse(await local('catalog-pokemon.json')).results
  const [, ...lines] = (await local('snapshots/dodrio-2026-12-30.csv')).trim().split(/\r?\n/)
  return rows.map(({productId, subTypeName}, index) => {
    const card = cards.find(c => c.productId === productId && c.printing === subTypeName && c.game === 'pokemon')
    const points = lines.filter(line => line.startsWith(card.cardId+',')).map(line => {
      const [,finish,days,limited,status,date,seen,amount,...rest] = line.split(',')
      if (rest.length || finish !== subTypeName || days !== '30' || limited !== '0' ||
          status !== 'ok' || !/^[01]$/.test(seen) || (seen === '0' && amount !== ''))
        throw Error('Unexpected sample format.')
      return {date,observed:seen==='1',usd:amount ? Number(amount) : null}
    })
    if (points.length !== 30) throw Error('Incomplete sample.')
    return {index,tcgplayerProductId:productId,printing:subTypeName,points}
  })
}

export function exportDays(results) {
  const lines = ['row_index,productId,subTypeName,date_utc,observed,observed_avg_usd']
  for (const {index,tcgplayerProductId:id,printing,points} of results) {
    if (!points.length) throw Error('No exact history for row '+index+'. Check the game, product ID and finish.')
    // Reject spreadsheet formulas and unsupported delimiters instead of rewriting a finish.
    if (!Number.isSafeInteger(index) || index < 0 || !Number.isSafeInteger(id) || id < 1 ||
        typeof printing !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9 .()\/+&'_-]*$/.test(printing))
      throw Error('Unsupported CSV identity or finish.')
    let previous = ''
    for (const {date,observed,usd} of points) {
      if (typeof date !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(date) ||
          !Number.isFinite(Date.parse(date)) || new Date(date).toISOString().slice(0,10) !== date ||
          date <= previous || typeof observed !== 'boolean' ||
          (usd !== null && (!Number.isFinite(usd) || usd <= 0)))
        throw Error('Invalid daily history.')
      previous = date
      lines.push([index,id,printing,date,Number(observed),observed ? usd : null].join(','))
    }
  }
  return lines.join('\n')+'\n'
}

export async function run(args, key = process.env.PULLPRICE_KEY) {
  const [mode, game, path, selection] = args
  if (mode === '--sample' && args.length === 1) return exportDays(await sample())
  if (mode !== '--selected' || args.length !== 4 || !key)
    throw Error('Run --sample or set PULLPRICE_KEY and use --selected GAME FILE SELECTION from join.mjs --preview.')
  let data
  try { data = JSON.parse(await readFile(path,'utf8')) }
  catch { throw Error('Cannot read catalog JSON.') }
  const rows = Array.isArray(data) ? data : Array.isArray(data?.results) ? data.results : [data]
  return exportDays(await joinSelected('tcgcsv',game,rows,selection,30,key))
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try { process.stdout.write(await run(process.argv.slice(2))) }
  catch (error) {
    console.error(error instanceof SyntaxError ? 'Invalid JSON response or sample.' : error.message)
    process.exitCode = 1
  }
}
