// Server-side only. Keep the key out of browsers, logs and links.
export function pullprice(key=process.env.PULLPRICE_KEY){
  if(typeof key!=='string'||!/^pp_(live|test)_[A-Za-z0-9_-]+$/.test(key))throw new Error('Set PULLPRICE_KEY on the server')
  async function get(route,ids,params,signal){
    const limit=route==='quotes'?100:50
    if(!Array.isArray(ids)||ids.length<1||ids.length>limit||new Set(ids).size!==ids.length||
      !Array.from(ids).every(n=>Number.isSafeInteger(n)&&n>0&&n<=999999999))
      throw new RangeError('Pass 1 to '+limit+' distinct numeric TCGplayer product IDs')
    const query=new URLSearchParams({tcgplayer_ids:ids.join(','),...params})
    const response=await fetch('https://api.pull-price.com/v1/'+route+'?'+query,{
      headers:{Authorization:'Bearer '+key,Accept:'application/json'},redirect:'error',
      signal:signal?AbortSignal.any([signal,AbortSignal.timeout(12000)]):AbortSignal.timeout(12000)})
    if(response.status!==200){
      const error=new Error('PullPrice returned HTTP '+response.status)
      error.status=response.status
      error.retryAfter=response.headers.get('retry-after')
      error.quotaReset=response.headers.get('x-quota-reset')
      throw error
    }
    const result=await response.json()
    if(!Array.isArray(result?.data))throw new Error('Unexpected PullPrice response')
    return result
  }
  return Object.freeze({
    quotes(ids,{signal}={}){return get('quotes',ids,{market_only:'true',max_age_days:'7'},signal)},
    history(ids,{days=30,signal}={}){
      if(!Number.isSafeInteger(days)||days<1||days>90)throw new RangeError('Choose 1 to 90 days')
      return get('history',ids,{days:String(days)},signal)
    }
  })
}
