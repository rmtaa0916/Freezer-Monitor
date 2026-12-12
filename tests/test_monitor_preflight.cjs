const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const src=fs.readFileSync(require('node:path').join(__dirname,'..','freezer_monitor_preflight.gs'),'utf8');
const context=vm.createContext({});vm.runInContext(src,context);
const now=1760000000000;
const base={"control":null,"lastRow":1,"gridRows":1000,"ownedTriggerCount":0,"renewalReview":false};
const cases=[
  [
    "empty log",
    {},
    {
      "trialState": "INACTIVE",
      "fullTrialCapacity": true,
      "availableRows": 999
    }
  ],
  [
    "actual historical capacity",
    {
      "lastRow": 879
    },
    {
      "logicalRemaining": 122,
      "gridRemaining": 121,
      "fullTrialCapacity": false
    }
  ],
  [
    "boundary 136 grid 1001",
    {
      "lastRow": 136,
      "gridRows": 1001
    },
    {
      "fullTrialCapacity": true,
      "availableRows": 865
    }
  ],
  [
    "boundary 136 grid 1000",
    {
      "lastRow": 136,
      "gridRows": 1000
    },
    {
      "fullTrialCapacity": false,
      "availableRows": 864
    }
  ],
  [
    "capacity one row short",
    {
      "lastRow": 137,
      "gridRows": 2000
    },
    {
      "fullTrialCapacity": false,
      "logicalRemaining": 864
    }
  ],
  [
    "large grid still logical limit",
    {
      "lastRow": 1001,
      "gridRows": 5000
    },
    {
      "availableRows": 0,
      "fullTrialCapacity": false
    }
  ],
  [
    "invalid rows",
    {
      "lastRow": 1001,
      "gridRows": 1000
    },
    {
      "availableRows": null,
      "fullTrialCapacity": false
    }
  ],
  [
    "unreadable log",
    {
      "lastRow": null
    },
    {
      "availableRows": null,
      "fullTrialCapacity": false
    }
  ],
  [
    "active trial",
    {
      "control": {
        "active": true,
        "ends": 1760000001000,
        "lease": null
      },
      "ownedTriggerCount": 1
    },
    {
      "trialState": "ACTIVE",
      "leaseState": "NONE",
      "ownedTriggerCount": 1
    }
  ],
  [
    "expired unresolved lease",
    {
      "control": {
        "active": true,
        "ends": 1760000000000,
        "lease": {
          "until": 1759999999999
        }
      }
    },
    {
      "trialState": "EXPIRED",
      "leaseState": "RECONCILIATION_REQUIRED"
    }
  ],
  [
    "active capture",
    {
      "control": {
        "active": true,
        "ends": 1760000001000,
        "lease": {
          "until": 1760000000001
        }
      }
    },
    {
      "leaseState": "ACTIVE"
    }
  ],
  [
    "unknown control",
    {},
    {
      "trialState": "UNKNOWN",
      "leaseState": "UNKNOWN"
    }
  ],
  [
    "renewal review",
    {
      "renewalReview": true
    },
    {
      "renewalReview": true
    }
  ],
  [
    "duplicate owned triggers",
    {
      "ownedTriggerCount": 2
    },
    {
      "ownedTriggerCount": 2
    }
  ],
  [
    "unreadable trigger state",
    {
      "ownedTriggerCount": null
    },
    {
      "ownedTriggerCount": null
    }
  ]
];
for(const [name,change,expected] of cases)test(name,()=>{if(name==='unknown control')change.control=undefined;const s={...base,...change};const before=JSON.stringify(s);const out=context.freezerMonitoringPreflightPolicy_(s,now);for(const [k,v] of Object.entries(expected))assert.equal(out[k],v,k);assert.equal(out.activationAuthorized,false);assert.equal(JSON.stringify(s),before);});
test('wrapper returns structured data and makes no writes',()=>{let released=0;const p={getProperty:()=>null};const c=vm.createContext({LockService:{getScriptLock:()=>({tryLock:()=>true,releaseLock:()=>released++})},PropertiesService:{getScriptProperties:()=>p},freezerReadTrialControl_:()=>null,freezerTrialTab_:(init)=>{assert.equal(init,false);return {getLastRow:()=>879,getMaxRows:()=>1000};},ScriptApp:{getProjectTriggers:()=>[{getHandlerFunction:()=> 'freezerScheduledTrialTick'}]}});vm.runInContext(src,c);const out=c.freezerMonitoringPreflight();assert.equal(out.fullTrialCapacity,false);assert.equal(out.ownedTriggerCount,1);assert.equal(out.activationAuthorized,false);assert.equal(released,1);});
test('busy lock returns without touching other services',()=>{const c=vm.createContext({LockService:{getScriptLock:()=>({tryLock:()=>false})}});vm.runInContext(src,c);assert.equal(c.freezerMonitoringPreflight().status,'MONITOR_BUSY');});
