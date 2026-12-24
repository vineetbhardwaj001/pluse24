import {build} from 'esbuild'
import {mkdir,copyFile} from 'node:fs/promises'
await mkdir('dist',{recursive:true})
await build({entryPoints:['web/main.jsx'],bundle:true,outfile:'dist/app.js',minify:true,jsx:'automatic',target:'es2022',legalComments:'eof',external:['/grain.svg']})
for (const file of ['index.html','grain.svg','mark.svg']) await copyFile('web/'+file,'dist/'+file)
