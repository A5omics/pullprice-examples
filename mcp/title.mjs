import {parseArgs} from 'node:util'
import {run} from './workflow.mjs'

// A short query finds candidates. Only the original title and exact identifiers
// can admit a result. Never expose unfiltered candidates to the quote workflow.
export function titleQuery(title) {
  if (typeof title !== 'string' || title.length > 300 || !title.trim() ||
      /[\p{C}@_]|:\/\/|www\.|bearer\s|\S\/\/\S/iu.test(title))
    throw new Error('Invalid card title')
  const words = title.match(/[\p{L}\p{N}]+/gu) ?? []
  const parts = words.filter(w=>w.length>=2 && /^[a-zA-Z0-9\u00c0-\uffff]+$/u.test(w)).slice(0,6)
  const q = parts.map(w=>w.slice(0,80)).join(' ').slice(0,80).trim()
  if (q.length<3) throw new Error('Invalid card title')
  return q
}

export async function byTitle(call,args) {
  const options=Object.fromEntries(['game','set','number','page','id','days','view'].map(k=>[k,{type:'string'}]))
  const {positionals,values:v,tokens}=parseArgs({args,options,allowPositionals:true,tokens:true})
  const [title]=positionals
  const code=/^[a-zA-Z0-9][a-zA-Z0-9-]{0,63}$/
  if (positionals.length!==1 || tokens.filter(t=>t.kind==='option').length!==Object.keys(v).length ||
      !v.game || !code.test(v.game) || (v.set!==undefined && !code.test(v.set)) ||
      (v.number!==undefined && !/^[A-Za-z0-9][A-Za-z0-9 ./-]{0,49}$/.test(v.number)))
    throw new Error('Invalid title filters')
  const query=titleQuery(title)
  const search=['search',query,...Object.entries(v).map(([k,value])=>'--'+k+'='+value)]
  return run(async (name,params)=>{
    const result=await call(name,params)
    if (name!=='searchCards') return result
    const data=result.data.filter(c=>c.name===title && c.game===v.game &&
      (!v.set || c.set.code===v.set) && (!v.number || c.collectorNumber===v.number))
    return {status:data.length?'exact_title_on_page':'no_exact_title_on_page',
      candidateTotal:result.total,page:result.page,nextPage:result.nextPage,
      moreCandidates:result.page*result.limit<result.total,data}
  },search)
}
