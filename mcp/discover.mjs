import {readFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'

// This directory contains identities only. Always check the live set before quoting.
const rows = JSON.parse(readFileSync(new URL('public-directory.json',import.meta.url),'utf8'))
const normalize = s => s.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase()
  .replace(/[’']/g,'').replace(/[^\p{L}\p{N}]+/gu,' ').trim()
const printedNumber = /^[A-Za-z0-9][A-Za-z0-9./ -]{0,49}$/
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

export function discover({by,value,page=1}) {
  if (typeof value!=='string' || /\p{C}/u.test(value) || value.length>(by==='product'?512:160) ||
      !Number.isSafeInteger(page) || page<1) throw Error('Check the search term and page.')
  value=value.trim()
  let matches
  if (by==='name') {
    const {term,number}=parseName(value)
    matches=rows.filter((_,i)=>names[i].includes(term) &&
      (number===undefined || rows[i][2].toLowerCase()===number))
  } else if (by==='product') {
    const id=productId(value)
    if (!id) throw Error('Use a TCGplayer product link or product ID.')
    matches=rows.filter(row=>String(row[1])===id)
  } else if (by==='number' && printedNumber.test(value)) {
    matches=rows.filter(row=>row[2].toLowerCase()===value.toLowerCase())
  } else throw Error('Use name, number or product with a valid value.')
  const offset=(page-1)*10
  if (page>1 && offset>=matches.length) throw Error('Page outside results. Start at page 1.')
  return {
    directoryUTC:'2026-12-29',sets:7,matches:matches.length,page,
    nextPage:offset+10<matches.length?page+1:null,
    next:matches.length ? 'Confirm the printing before using lookupPublicCard with lookup. Verify the returned identity and date.' :
      'No match in this snapshot. Check the full catalog at https://api.pull-price.com/find',
    candidates:matches.slice(offset,offset+10).map(([edition,tcgplayerProductId,collectorNumber,name])=>({
      name,collectorNumber,edition,tcgplayerProductId,
      source:'https://api.pull-price.com/prices/'+edition+'#product-'+tcgplayerProductId,
      lookup:{edition,by:'product',value:String(tcgplayerProductId)}
    }))
  }
}

if (process.argv[1]===fileURLToPath(import.meta.url)) {
  const [by,value,page='1',extra]=process.argv.slice(2)
  try {
    if (extra!==undefined || !/^[1-9]\d*$/.test(page)) throw Error('Usage: node discover.mjs name|number|product VALUE [PAGE]')
    console.log(JSON.stringify(discover({by,value,page:Number(page)}),null,2))
  } catch (error) {
    console.error(error.message)
    process.exitCode=1
  }
}
