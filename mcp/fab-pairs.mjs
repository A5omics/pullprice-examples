import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'

const snapshot='2026-12-30'
let index

function directory(){
  const bytes=readFileSync(new URL('../fab-marvel-'+snapshot+'.json',import.meta.url))
  if(createHash('sha256').update(bytes).digest('hex')!=='79dd3d26a2669edf86835eccf2b9a431f446159a4a80d33534e2c14b1d1b28f7')
    throw Error('Unexpected pair directory revision')
  const result=new Map()
  for(const pair of JSON.parse(bytes)){
    const products=pair.map(c=>({
      name:c.name,printing:c.price_printing,tcgplayerProductId:c.tcgplayer_product_id,
      cardId:c.card_id,url:'https://pull-price.com/cards/flesh-blood-tcg/'+c.set_code+'/'+c.slug
    }))
    const collectorNumber=pair[0].collector_number
    for(const key of [collectorNumber,...products.map(p=>String(p.tcgplayerProductId))])
      result.set(key,{collectorNumber,setCode:pair[0].set_code,products})
  }
  return result
}

export function matchFabPair(value){
  index??=directory()
  const pair=index.get(value.toUpperCase())
  if(!pair)return {snapshot,status:'outside_sample',products:[],finder:'https://api.pull-price.com/find?via=github'}
  const [normal,foil]=pair.products.map(p=>p.tcgplayerProductId)
  return {snapshot,status:'matched',...pair,
    selectedProductId: /^\d+$/.test(value)?Number(value):null,
    lookup:{name:'resolvePublicCardLinks',arguments:{urls:pair.products.map(p=>p.url),includeMarket:true}},
    preview:'https://api.pull-price.com/try?via=github&product='+normal+'&compare='+foil}
}
