import {build} from 'esbuild'
import {mkdir,copyFile} from 'node:fs/promises'
await mkdir('dist',{recursive:true})
await build({entryPoints:['web/main.jsx'],bundle:true,outfile:'dist/app.js',minify:true,jsx:'automatic',target:'es2022',legalComments:'eof',external:['/grain.svg','/assets/*']})
for (const file of ['index.html','grain.svg','mark.svg']) await copyFile('web/'+file,'dist/'+file)
const assets=['ai-robot.png','backend-development.png','backend-topic.png','backend-course.png','books.png','certificate-frame.png','cloud-devops.png','cloud-network.png','codex-computer.png','codex-ticket.png','cream-ticket.png','feed-network.png','frontend.png','http-rest.png','http-rest-preview.png','loading-rays.png','mountain.png','opensource-hand.png','orange-ticket.png','profile-avatar.png','profile-portrait.png','profile-ticket.png','satellite-dish.png']
await mkdir('dist/assets',{recursive:true})
for (const file of assets) await copyFile('web/assets/'+file,'dist/assets/'+file)
