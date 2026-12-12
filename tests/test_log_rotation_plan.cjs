const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const c=vm.createContext({});vm.runInContext(fs.readFileSync(require('node:path').join(__dirname,'..','freezer_log_rotation_plan.gs'),'utf8'),c);
const base={"lastRow":879,"gridRows":1000,"sourceDigest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","schemaVerified":true,"trialState":"INACTIVE","leaseState":"NONE","ownedTriggerCount":0,"renewalReview":false,"receiptsReconciled":true,"currentSourceDigest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"};
const cases=[
  [
    "historical log",
    {},
    "ARCHIVE_REQUIRED"
  ],
  [
    "active trial",
    {
      "trialState": "ACTIVE"
    },
    "BLOCKED"
  ],
  [
    "expired unreconciled trial",
    {
      "trialState": "EXPIRED"
    },
    "BLOCKED"
  ],
  [
    "lease unresolved",
    {
      "leaseState": "RECONCILIATION_REQUIRED"
    },
    "BLOCKED"
  ],
  [
    "visible trigger remains",
    {
      "ownedTriggerCount": 1
    },
    "BLOCKED"
  ],
  [
    "unknown trigger count",
    {
      "ownedTriggerCount": null
    },
    "BLOCKED"
  ],
  [
    "renewal pending",
    {
      "renewalReview": true
    },
    "BLOCKED"
  ],
  [
    "unreconciled receipts",
    {
      "receiptsReconciled": false
    },
    "BLOCKED"
  ],
  [
    "invalid schema",
    {
      "schemaVerified": false
    },
    "BLOCKED"
  ],
  [
    "invalid digest",
    {
      "sourceDigest": "missing"
    },
    "BLOCKED"
  ],
  [
    "verified archive",
    {
      "archive": {
        "distinctPrivateTarget": true,
        "schemaVerified": true,
        "rowCount": 879,
        "sourceDigest": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "readbackDigest": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "readbackVerified": true
      }
    },
    "OWNER_REVIEW_READY"
  ],
  [
    "archive wrong rows",
    {
      "archive": {
        "distinctPrivateTarget": true,
        "schemaVerified": true,
        "rowCount": 878,
        "sourceDigest": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "readbackDigest": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "readbackVerified": true
      }
    },
    "BLOCKED"
  ],
  [
    "archive wrong hash",
    {
      "archive": {
        "distinctPrivateTarget": true,
        "schemaVerified": true,
        "rowCount": 879,
        "sourceDigest": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "readbackDigest": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
        "readbackVerified": true
      }
    },
    "BLOCKED"
  ],
  [
    "archive same or public target",
    {
      "archive": {
        "distinctPrivateTarget": false,
        "schemaVerified": true,
        "rowCount": 879,
        "sourceDigest": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "readbackDigest": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "readbackVerified": true
      }
    },
    "BLOCKED"
  ],
  [
    "source changed",
    {
      "archive": {
        "distinctPrivateTarget": true,
        "schemaVerified": true,
        "rowCount": 879,
        "sourceDigest": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "readbackDigest": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "readbackVerified": true
      },
      "currentSourceDigest": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
    },
    "BLOCKED"
  ],
  [
    "empty new log",
    {
      "lastRow": 1,
      "gridRows": 1001
    },
    "CAPACITY_AVAILABLE"
  ],
  [
    "logical vs physical cap",
    {
      "lastRow": 136,
      "gridRows": 1000
    },
    "ARCHIVE_REQUIRED"
  ]
];
for(const [name,delta,status] of cases)test(name,()=>{const s={...base,...delta};const before=JSON.stringify(s);const out=c.freezerPlanLogRotation_(s);assert.equal(out.status,status);assert.equal(out.activationAuthorized,false);assert.equal(out.writeAuthorized,false);assert.equal(out.deleteHistoricalRows,false);assert.equal(JSON.stringify(s),before);});
test('actual capacity distinguishes grid and logical cap',()=>{const r=c.freezerPlanLogRotation_(base);assert.equal(r.historicalDataRows,878);assert.equal(r.remainingPhysicalRows,121);assert.equal(r.remainingLogicalRows,122);assert.equal(r.targetMinimumGridRows,1001);});
