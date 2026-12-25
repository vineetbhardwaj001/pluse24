import {build} from 'esbuild'
import {mkdir,copyFile,readdir,rm} from 'node:fs/promises'
await mkdir('dist',{recursive:true})
await build({entryPoints:['web/main.jsx'],bundle:true,outfile:'dist/app.js',minify:true,jsx:'automatic',target:'es2022',legalComments:'eof',external:['/grain.svg','/assets/*']})
for (const file of ['index.html','grain.svg','mark.svg']) await copyFile('web/'+file,'dist/'+file)
await mkdir('dist/assets',{recursive:true})
const assets=(await readdir('web/assets')).filter(file=>file.endsWith('.webp')&&file!=='codex-ticket.webp')
await rm('dist/assets/codex-ticket.webp',{force:true})
for (const file of assets) {
 await copyFile('web/assets/'+file,'dist/assets/'+file)
 await rm('dist/assets/'+file.replace(/\.webp$/i,'.png'),{force:true})
}
