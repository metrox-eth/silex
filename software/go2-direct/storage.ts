// Only the device profile uses the native Keychain; browser state is per run.
const mem=new Map<string,string>()
export const localStorage={setItem:(k:string,v:string)=>{mem.set(k,v)},getItem:(k:string)=>mem.get(k)??null,removeItem:(k:string)=>{mem.delete(k)},clear:()=>mem.clear()}
