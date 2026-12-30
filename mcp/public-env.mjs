// Forward only this fixed opt-in for synthetic checklist checks. Never put
// credentials, test flags or arbitrary process variables in a saved config.
export function readerEnv(path, source=process.env) {
  return source.PULLPRICE_SYNTHETIC_CHECK === '1'
    ? {PATH:path, PULLPRICE_SYNTHETIC_CHECK:'1'}
    : {PATH:path}
}
