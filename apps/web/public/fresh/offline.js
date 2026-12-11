const databaseName = 'freshlens-offline-v1';
let dbPromise;
function database() {
  if (!dbPromise) {
    dbPromise = new Promise((resolve,reject)=>{
      const request = indexedDB.open(databaseName,1);
      request.onupgradeneeded = ()=>{
        request.result.createObjectStore('queue',{keyPath:'key'});
        request.result.createObjectStore('state');
      };
      request.onsuccess = ()=>resolve(request.result);
      request.onerror = ()=>reject(request.error);
    });
  }
  return dbPromise;
}
async function useStore(name,mode,action) {
  const db = await database();
  return new Promise((resolve,reject)=>{
    const tx = db.transaction(name,mode);
    const result = action(tx.objectStore(name));
    tx.oncomplete = ()=>resolve(result.result);
    tx.onerror = ()=>reject(tx.error || result.error);
    tx.onabort = ()=>reject(tx.error || new Error('Offline storage transaction cancelled.'));
  });
}
const queuePut = job => useStore('queue','readwrite',store=>store.put(job));
const queueList = () => useStore('queue','readonly',store=>store.getAll());
const queueRemove = key => useStore('queue','readwrite',store=>store.delete(key));
const saveState = data => useStore('state','readwrite',store=>store.put(data,'latest'));
const loadState = () => useStore('state','readonly',store=>store.get('latest'));
const clearOffline = async () => {
  await useStore('queue','readwrite',store=>store.clear());
  await useStore('state','readwrite',store=>store.clear());
};
export {queuePut,queueList,queueRemove,saveState,loadState,clearOffline};
