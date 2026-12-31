import {matchFabPair} from './fab-pairs.mjs'
import {readFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'

// This directory contains identities only. Always check the live set before quoting.
const rows = JSON.parse(readFileSync(new URL('public-directory.json',import.meta.url),'utf8'))
const normalize = s => s.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase()
  .replace(/[’']/g,'').replace(/[^\p{L}\p{N}]+/gu,' ').trim()
const printedNumber = /^[A-Za-z0-9][A-Za-z0-9./ -]{0,49}$/
const urls = JSON.parse(readFileSync(new URL('public-pages.json',import.meta.url),'utf8'))
for (const row of rows) row.push(urls[row[1]])
const pages = new Map(rows.map(row=>[row[4],row]))
const names = rows.map(row=>normalize(row[3]))

// Never follow pasted links. Only a decimal ID can reach the checklist reader.
export function productId(value) {
  if (typeof value!=='string' || value.length>512 || /[\p{C}\\]/u.test(value)) return null
  const text=value.trim()
  const direct=/^(?:id: *)?([1-9]\d{0,8})$/i.exec(text)
  if (direct) return direct[1]
  const match=/^(?:https?:\/\/)?(?:www\.)?tcgplayer\.com\/product\/([1-9]\d{0,8})(?:[/?#]|$)/i.exec(text)
  if (!match) return null
  const url=new URL(/^https?:/i.test(text)?text:'https://'+text)
  const id=/^\/product\/([1-9]\d{0,8})(?:\/|$)/i.exec(url.pathname)?.[1]
  return id===match[1]?id:null
}

export function parseName(value) {
  const [label,suffix,...extra]=value.split('#')
  const number=suffix?.trim().toLowerCase()
  if (extra.length || (number!==undefined && !printedNumber.test(number)))
    throw Error('Use a name followed by # and the exact collector number.')
  const term=normalize(label)
  if ([...term.replaceAll(' ','')].length<3) throw Error('Enter at least three letters or digits.')
  return {term,number}
}

// A prefilled form gives the user a way to check an ID. It is never proof
// that the product exists, has a price or has any history.
export function catalogCheck(value,edition) {
  const id=productId(value)
  if (!id) throw Error('Use a TCGplayer product link or product ID.')
  const check={tcgplayerProductId:Number(id),preview:'https://api.pull-price.com/try?via=github&product='+id}
  if (edition) {
    const row=rows.find(r=>String(r[1])===id && r[0]!==edition)
    if (row) check.candidate=candidate(row)
  }
  return check
}

function candidate([edition,tcgplayerProductId,collectorNumber,name,card]) {
  return {name,collectorNumber,edition,tcgplayerProductId,card,
    preview:catalogCheck(String(tcgplayerProductId)).preview,
    source:'https://api.pull-price.com/prices/'+edition+'#product-'+tcgplayerProductId,
    lookup:{edition,by:'product',value:String(tcgplayerProductId)}}
}

// A missing leading zero can hide multiple printings. Only offer directory
// identities on an exact miss. Never turn a suggestion into a quoted row.
export function numberHelp({by,value,edition},matched=[]) {
  if (matched.length && (by!=='name' || value.includes('#'))) return {}
  let term,number,inferred=false
  if (by==='number') number=value
  else if (by==='name' && value.includes('#')) {
    const parsed=parseName(value)
    term=parsed.term
    number=parsed.number
  } else if (by==='name') {
    // Try a trailing collector code as a separate clue.
    // A number can be part of the title. Never promote a guess to a match.
    const clue=/^(.+?)\s+([a-z]{0,6}\d{1,6} ?\/\/ ?[a-z]{0,6}\d{1,6}|[a-z]{0,6}\d{1,6}(?:-?[a-z])?|\d{1,4}\/\d{1,4})$/i.exec(value.trim())
    if (!clue) return {}
    term=normalize(clue[1])
    if ([...term.replaceAll(' ','')].length<3) return {}
    number=clue[2].toLowerCase()
    inferred=true
  } else return {}
  const eligible=([set],i)=>(!edition || edition===set) && (!term || names[i].includes(term))
  if (inferred) {
    const exact=rows.filter((row,i)=>row[2].toLowerCase()===number && eligible(row,i) && !matched.includes(row))
    if (exact.length) return {
      numberSuggestions:exact.map(candidate),
      next:matched.length ? 'Other printings share this collector number. Check numberSuggestions and confirm the set and finish before choosing a product.' :
        'No title match. Could the last word be a collector number? Confirm the set, number and printing before using a suggested lookup. Verify the live identity and date before quoting.'
    }
  }
  if (matched.length) return {}
  const parts=/^([0-9]{1,3})\/([0-9]{1,4})$/.exec(number)
  if (!parts) {
    if (!term || !/^(?:[1-9][0-9]{0,3}|0[0-9]{1,3})$/.test(number)) return {}
    const possible=rows.filter((row,i)=>{
      if (!eligible(row,i) || !row[0].startsWith('pokemon-')) return false
      const printed=/^([0-9]{1,4})\/[0-9]{1,4}$/.exec(row[2])?.[1]
      return printed && (printed===number || printed.replace(/^0+/,'')===number)
    })
    if (!possible.length) return {}
    return {
      numberSuggestions:possible.map(candidate),
      next:'No exact match. Ask the user to confirm the full collector number, set and artwork before using a suggested lookup. Verify the returned printing and date before quoting.'
    }
  }
  const options=new Set()
  for (let width=parts[1].length+1;width<=4;width++)
    options.add(parts[1].padStart(width,'0')+'/'+parts[2])
  const hits=rows.filter((row,i)=>options.has(row[2]) && eligible(row,i))
  if (!hits.length) return {}
  return {
    numberSuggestions:hits.map(candidate),
    next:'No exact match. Check the printed leading zeros and set logo. Ask which printing the user has before running a suggested lookup. Verify the ID, number, finish and date before quoting.'
  }
}

// Match a catalog title as a whole. Removing a suffix and searching by
// name could silently switch editions or discard a finish or product ID.
const setNames={
  'pokemon-prize-pack-series':'Prize Pack Series Cards',
  'pokemon-151':'SV: Scarlet & Violet 151',
  'pokemon-scarlet-violet':'SV01: Scarlet & Violet Base Set',
  'mtg-final-fantasy':'FINAL FANTASY',
  'mtg-foundations':'Foundations',
  'fab-part-the-mistveil':'Part the Mistveil',
  'fab-welcome-to-rathe':'Welcome to Rathe'
}
let titleIndex
function titleRows(value) {
  const key=value.replace(/ price(?: history)? \| PullPrice$/,'')
  if (key===value) return []
  if (!titleIndex) {
    const index=new Map()
    for (const row of rows) {
      const [set,id,number,name,url]=row
      const extra=number && !name.toLowerCase().split(/\s+/).includes(number.toLowerCase())
      let label=extra ? name+' '+number : name
      if (set==='fab-part-the-mistveil') {
        const pair=matchFabPair(String(id))
        const card=pair.products.find(p=>p.tcgplayerProductId===id && p.url===url)
        if (card) label+=' · '+card.printing
      }
      const code=number.toLowerCase().replace(/[^a-z0-9]+/g,'-')
      if (url.endsWith('-'+id) || url.endsWith(code?'-'+code+'-2':'-2')) label+=' · TCGplayer #'+id
      const title=label+' · '+setNames[set]
      if (!index.has(title)) index.set(title,[])
      index.get(title).push(row)
    }
    titleIndex=index
  }
  return titleIndex.get(key)??[]
}

const editions = new Set(rows.map(row=>row[0]))
export function discover({by,value,page=1,edition}) {
  if (edition!==undefined && (!editions.has(edition) || !['name','number'].includes(by)))
    throw Error('Choose a public edition only for a name or collector number.')
  if (typeof value!=='string' || /\p{C}/u.test(value) || value.length>(by==='product'||by==='card'?512:160) ||
      !Number.isSafeInteger(page) || page<1) throw Error('Check the search term and page.')
  value=value.trim()
  const title=by==='name' && value.endsWith(' | PullPrice')
  let matches
  if (title) matches=titleRows(value)
  else if (by==='name') {
    const {term,number}=parseName(value)
    matches=rows.filter((_,i)=>names[i].includes(term) &&
      (number===undefined || rows[i][2].toLowerCase()===number))
  } else if (by==='card') {
    // Match a local identity only. Never request or echo a pasted URL.
    const url=value.split(/[?#]/,1)[0].replace(/\/$/,'')
    if (!/^https:\/\/pull-price\.com\/cards\/[a-z0-9-]+\/[A-Za-z0-9_-]+\/[A-Za-z0-9_-]+$/.test(url))
      throw Error('Use an HTTPS PullPrice card page.')
    const row=pages.get(url)
    matches=row?[row]:[]
  } else if (by==='product') {
    const id=productId(value)
    if (!id) throw Error('Use a TCGplayer product link or product ID.')
    matches=rows.filter(row=>String(row[1])===id)
  } else if (by==='number' && printedNumber.test(value)) {
    matches=rows.filter(row=>row[2].toLowerCase()===value.toLowerCase())
  } else throw Error('Use card, name, number or product with a valid value.')
  const setCounts={}
  if (by==='name' || by==='number') {
    for (const [set] of matches) setCounts[set]=(setCounts[set]??0)+1
    if (edition) matches=matches.filter(row=>row[0]===edition)
  }
  const offset=(page-1)*10
  if (page>1 && offset>=matches.length) throw Error('Page outside results. Start at page 1.')
  // Count all matches. The last page of a larger search can also have two rows.
  const pair=matches.length===2 && matches[0][1]!==matches[1][1]
  const candidates=matches.slice(offset,offset+10).map(candidate)
  return {
    directoryUTC:'2026-12-30',sets:7,matches:matches.length,page,
    ...(['name','number'].includes(by) ? {setCounts} : {}),
    ...(edition ? {edition} : {}),
    nextPage:offset+10<matches.length?page+1:null,
    ...(pair ? {
      comparisonLookup:{edition:'auto',values:candidates.map(c=>c.lookup.value)},
      comparisonPreview:candidates[0].preview+'&compare='+candidates[1].tcgplayerProductId
    } : {}),
    next:pair ? 'Confirm the printing or compare both with lookupPublicCards using comparisonLookup. The history preview is a form. Verify each live identity, printing and date before quoting.' :
      matches.length ? 'Confirm the printing before using lookupPublicCard with lookup. Verify the returned identity and date.' :
      edition && Object.keys(setCounts).length ? 'No match in this edition. Confirm the set before searching another edition from setCounts.' :
      by==='card' ? 'Outside this snapshot. Use resolvePublicCardLinks for live identity verification. No price has been checked.' :
      by==='product' ? 'No match in the seven-set snapshot. Offer the catalogChecks preview to check this ID. Verify the printing and availability before quoting.' :
      'No match in this snapshot. Check the full catalog at https://api.pull-price.com/find',
    ...(!matches.length && by==='product' ? {catalogChecks:[catalogCheck(value)]} : {}),
    ...(!title ? numberHelp({by,value,edition},matches) : {}),
    candidates
  }
}

if (process.argv[1]===fileURLToPath(import.meta.url)) {
  const [by,value,page='1',edition,extra]=process.argv.slice(2)
  try {
    if (extra!==undefined || !/^[1-9]\d*$/.test(page)) throw Error('Usage: node discover.mjs card|name|number|product VALUE [PAGE [EDITION]]')
    console.log(JSON.stringify(discover({by,value,page:Number(page),edition}),null,2))
  } catch (error) {
    console.error(error.message)
    process.exitCode=1
  }
}
