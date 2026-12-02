# Placeflow MongoDB Read-Only Role Checklist (D2-b Fallback)

**Audience**: Human Database Administrator (`shivendra911`)  
**Context**: Decision D2(b) Disaster Recovery Fallback Protocol  
**Notice**: The agent MUST NEVER execute MongoDB role creation or create database users. This document provides reference instructions for human administrators only.

---

## 1. Overview
Under primary architecture Decision D2(a), the Meridian Life Layer accesses Placeflow exclusively through its authenticated REST API using the student's Bearer token. 

If institutional API access is ever disrupted or an offline graduation archival process is required, the human administrator can provision a strictly read-only MongoDB user scoped to read-only collections.

---

## 2. Administrator Execution Commands (`mongosh`)

Execute these commands in the MongoDB shell connected to replica set `rs0` as an administrator:

```javascript
// 1. Switch to the institutional placement database
use college_placement_db;

// 2. Create custom read-only role scoped to candidate dossiers only
db.createRole({
  role: "placeflowReadOnlyRole",
  privileges: [
    {
      resource: { db: "college_placement_db", collection: "students" },
      actions: [ "find" ]
    },
    {
      resource: { db: "college_placement_db", collection: "student_academic_records" },
      actions: [ "find" ]
    },
    {
      resource: { db: "college_placement_db", collection: "course_registrations" },
      actions: [ "find" ]
    }
  ],
  roles: []
});

// 3. Create the read-only service user (replace <SECURE_PASSWORD> with a strong generated secret)
db.createUser({
  user: "placeflow_life_reader",
  pwd: "<SECURE_PASSWORD>",
  roles: [
    { role: "placeflowReadOnlyRole", db: "college_placement_db" }
  ]
});
```

---

## 3. Security Invariants
- **No Write Privileges**: User `placeflow_life_reader` must never have `insert`, `update`, `remove`, `dropCollection`, or `createIndex` permissions.
- **No Access to Sensitive IAM Collections**: Must not have read access to `accounts`, `sessions`, `auth_credentials`, or `audit_ledger`.
- **Read-Only Verification**:
  ```javascript
  // Verify user cannot write
  db.auth("placeflow_life_reader", "<SECURE_PASSWORD>");
  db.students.updateOne({ student_id: "test" }, { $set: { test: true } });
  // Must return: MongoServerError: not authorized
  ```
