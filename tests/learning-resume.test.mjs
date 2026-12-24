import test from 'node:test'
import assert from 'node:assert/strict'
import {latestLearning,resumeCourse} from '../web/learning-resume.js'
const courses=['backend','ai','frontend','cloud'].map(id=>({id,modules:[{title:'Start'},{title:'Next'},{title:'Finish'}]}))
test('new learner is not falsely shown as continuing',()=>{
 const r=latestLearning({courses,progress:{},recent:null})
 assert.equal(r.course.id,'backend')
 assert.equal(r.started,false)
 assert.equal(r.href,'#lesson/backend/0')
})
test('recent lesson without any completed modules changes featured course',()=>{
 const r=latestLearning({courses,progress:{backend:[0]},recent:{course:'frontend',module:1,updated:1}})
 assert.equal(r.course.id,'frontend')
 assert.equal(r.started,true)
 assert.equal(r.href,'#lesson/frontend/1')
})
test('completed last lesson resumes next incomplete lesson',()=>{
 const r=latestLearning({courses,progress:{ai:[0]},recent:{course:'ai',module:0,updated:2}})
 assert.equal(r.href,'#lesson/ai/1')
})
test('fully complete course stays featured and opens review path',()=>{
 const r=latestLearning({courses,progress:{cloud:[0,1,2]},recent:{course:'cloud',module:2,updated:3}})
 assert.equal(r.complete,true)
 assert.equal(r.href,'#course/cloud')
})
test('course detail uses its own progress, not another course activity',()=>{
 assert.equal(resumeCourse({courses,progress:{backend:[0]},recent:{course:'cloud',module:2}},courses[0]).index,1)
})
test('profile handles unloaded data',()=>assert.equal(latestLearning(null),null))
