import cues from './reading.json'

// Use the recorded clock only while the manuscript matches the take.
export function reading(id,voice){
 const lines=cues[id]
 if(!lines?.length)return null
 if(voice&&voice.split('\n').map(s=>s.split('｜').at(-1)).join('')!==lines.map(c=>c.text).join(''))return null
 return seconds=>{
  const ms=seconds*1000
  const c=lines.findLast(line=>ms>=line.start)
  return c&&ms<c.end?(id==='rustle'?'':c.speaker+'｜')+c.text:''
 }
}
