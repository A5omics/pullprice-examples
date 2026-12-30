// Bundled after workflow and transport. Validate the search fields normally checked by MCP.
import {pathToFileURL} from 'node:url'
export async function execute(args) {
  const invoke=async (name,input)=>{
    if (name==='searchCards') {
      input.page ??= 1
      const code=/^[a-zA-Z0-9][a-zA-Z0-9-]{0,63}$/
      verify(code.test(input.game) && (input.set===undefined || code.test(input.set)))
      numberMode(input.collector_number)
      if (input.exact_name!==undefined) {
        verify(input.q===undefined && exactTitle.test(input.exact_name))
      } else {
        verify(input.q.length>=3 && input.q.length<=80 && input.q.split(' ').length<=6)
        verify(!/(?:\/\/|www\.|pp_(?:live|test)_)/i.test(input.q) && /^[\p{L}\p{M}\p{N} .,!?'’():+#&/–-]+$/u.test(input.q))
      }
    }
    if (name!=='estimateBatchHistory' && !process.env.PULLPRICE_KEY?.trim()) {
      // Only a validated, single public product ID can go into a link.
      const ids=input.tcgplayer_ids
      const single=ids?.length===1 && Number.isSafeInteger(ids[0]) && ids[0]>0 && ids[0]<1e9
      const setup=single
        ? 'Preview this product or get a free key at https://api.pull-price.com/agents?product='+ids[0]+'#start-request'
        : 'Get a free key at https://api.pull-price.com/signup?via=agents'
      throw new ToolError(setup+'\nSet PULLPRICE_KEY in your local environment and rerun the command. Keep the key out of chat.')
    }
    const response=await call(tools[name],input,new AbortController().signal)
    if (response.isError) throw new ToolError(response.content[0].text)
    return response.structuredContent
  }
  const output=args[0]==='title' ? await byTitle(invoke,args.slice(1)) : await run(invoke,args)
  if (output.view==='summary' || output.view==='observations') {
    for (const row of output.data ?? [output.history]) {
      if (!row || (!row.summary && !row.observations)) continue
      const n=row.summary?.observedCount ?? row.observations.length
      row.coverage={observedDays:n,daysWithoutObservedAverage:output.days-n,
        comparison:n<2?'insufficient_observations':n<output.days?'partial_window':'full_window'}
    }
  }
  return output
}
class ToolError extends Error {}
const usage=`node pullprice.mjs estimate PRODUCTS REFRESHES_PER_MONTH DAYS
node pullprice.mjs exact "Exact catalog title" --game CODE [--set CODE] [--number TEXT] [--page 1-20]
node pullprice.mjs title "Exact catalog title" --game CODE [--set CODE] [--number TEXT] [--page 1-20]
node pullprice.mjs search "Card name" --game CODE [--set CODE] [--number TEXT] [--page 1-20]
node pullprice.mjs watch PRODUCT_ID:CARD_UUID [...] [--max-age-days 0-7 | --days 1-90 [--view summary|observations]]`
if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  const args=process.argv.slice(2)
  if (!args.length || args[0]==='--help') console.log(usage)
  else try {
    console.log(JSON.stringify(await execute(args),null,2))
  } catch (error) {
    console.error(error instanceof ToolError ? error.message : 'Check the printing and command arguments.\n'+usage)
    process.exitCode=1
  }
}
