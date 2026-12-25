import {build} from 'esbuild'
import {mkdir,copyFile} from 'node:fs/promises'
await mkdir('dist',{recursive:true})
await build({entryPoints:['web/main.jsx'],bundle:true,outfile:'dist/app.js',minify:true,jsx:'automatic',target:'es2022',legalComments:'eof',external:['/grain.svg','/assets/*']})
for (const file of ['index.html','grain.svg','mark.svg']) await copyFile('web/'+file,'dist/'+file)
const assets=['ai-robot.png','backend-development.png','books.png','cloud-devops.png','cream-ticket.png','frontend.png','http-rest.png','loading-rays.png','orange-ticket.png','satellite-dish.png']
await mkdir('dist/assets',{recursive:true})
for (const file of assets) await copyFile('web/assets/'+file,'dist/assets/'+file)
