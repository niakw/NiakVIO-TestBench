'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const gate = path.resolve(process.argv[2] || '');
const root = fs.mkdtempSync(path.join(os.tmpdir(), 'native-coverage-scope-'));
const log = path.join(root,'native.log');
const base = [
  'FIELD_NATIVE_CORPUS_BEGIN client=tv fixture=fixture providers=1',
  'FIELD_NATIVE_RESULT client=tv fixture=fixture provider64=dGVzdA request_type=movie count=2',
  'FIELD_NATIVE_PLAYER client=tv fixture=fixture provider64=dGVzdA request_type=movie index=0',
  'FIELD_NATIVE_PLAYER client=tv fixture=fixture provider64=dGVzdA request_type=movie index=1',
];
const mutate=(i,from,to)=>base.map((l,j)=>i===j?l.replace(from,to):l);
const cases=[
  ['valid',base,0],
  ['duplicate index',[...base,base[2]],0],
  ['out of range',mutate(3,'index=1','index=9'),1],
  ['missing index',mutate(2,'index=0',''),1],
  ['negative index',mutate(2,'index=0','index=-1'),1],
  ['fraction index',mutate(2,'index=0','index=0.5'),1],
  ['hex index',mutate(2,'index=0','index=0x0'),1],
  ['orphan',[...base,base[2].replace('request_type=movie','request_type=tv')],1],
  ['missing route',mutate(2,'request_type=movie',''),1],
  ['conflicting counts',[...base,base[1].replace('count=2','count=1')],1],
  ['conflicting corpus',[...base,base[0].replace('providers=1','providers=2')],1],
  ['extra corpus result',[...base,base[1].replace('fixture=fixture','fixture=extra').replace('count=2','count=0')],1],
  ['invalid count',mutate(1,'count=2','count=NaN').slice(0,2),1],
  ['missing count',mutate(1,'count=2','').slice(0,2),1],
  ['zero count',[base[0],base[1].replace('count=2','count=0')],0],
  ['zero with player',[base[0],base[1].replace('count=2','count=0'),base[2]],1],
  ['missing identity',mutate(1,'provider64=dGVzdA','').slice(0,2),1],
  ['PR bounded',[base[0],base[1].replace('count=2','count=9'),...base.slice(2)],0,'pull_request'],
  ['deep exhaustive',[base[0],base[1].replace('count=2','count=9'),...base.slice(2)],1],
];
try {
  for (const [name,rows,expected,event='push'] of cases) {
    fs.writeFileSync(log,rows.join('\n')+'\n');
    const result=spawnSync(process.execPath,[gate,'--streams','all',log],{
      encoding:'utf8',timeout:10000,
      env:{...process.env,GITHUB_EVENT_NAME:event,NIAKVIO_PR_STREAM_LIMIT:'2'},
    });
    assert.equal(result.error,undefined,name);
    assert.equal(result.status,expected,name+': '+result.stdout+result.stderr);
    assert.match(result.stdout,expected===0?/state=passed/:/state=failed/,name);
  }
  console.log('FIELD_TESTBENCH_READER_COVERAGE scope=synthetic_only passed='+cases.length+' total='+cases.length+' native_client_tested=false repairs=0 publication_authority=false');
} finally {fs.rmSync(root,{recursive:true,force:true});}
