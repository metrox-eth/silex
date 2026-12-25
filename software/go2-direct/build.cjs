const esbuild=require('esbuild'),fs=require('fs'),path=require('path');
let raw=esbuild.buildSync({entryPoints:['pilot.ts'],platform:'browser',bundle:true,format:'iife',target:'safari16',drop:['console','debugger'],minify:true,charset:'ascii',inject:[path.resolve('storage.ts')],write:false,legalComments:'none'}).outputFiles[0].text;
const html=fs.readFileSync('surface.html','utf8').replace('__CODE__',()=>raw.replace(/<\/script/gi,'<\\/script'));
fs.writeFileSync('air.html',html);
let code=fs.readFileSync('shell.js','utf8').replace('__DOCUMENT__',()=>('[\n'+Array.from(html.matchAll(/[\s\S]{1,600}/gu),m=>JSON.stringify(m[0])).join(',\n')+'\n].join("")'))
const license=[fs.readFileSync('upstream/LICENSE','utf8'),fs.readFileSync('node_modules/node-forge/LICENSE','utf8'),fs.readFileSync('node_modules/fflate/LICENSE','utf8')].join('\n\n');
code+='\n// Unitree UI, legion1581, 870c21a. Adapted for Scriptable.\n'+license.split('\n').map(s=>'// '+s).join('\n')+'\n';
fs.writeFileSync('Go2-Direct.js',code);
fs.writeFileSync('Go2-Direct.scriptable',JSON.stringify({
  name:'Go2 Direct SILEX',always_run_in_app:true,icon:{color:'teal',glyph:'rocket'},script:code
})+'\n');
console.log('Built',code.length,'characters');
