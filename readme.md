# Backend Exercise: Carbon Credit Ledger

This project is a small REST API prototype for tracking the lifecycle of carbon credits, built with FastAPI.

---

## Reflection

### How did you design the ID so it’s always the same for the same input?

To create a deterministic ID, I treated the core attributes of a record (`project_name`, `registry`, `vintage`, and `quantity`) as the source of truth for its identity. The goal was to create a unique and repeatable "fingerprint" from this data.

My approach was to:
1.  **Create a Canonical Representation:** I first convert the incoming record data into a consistent format. The best way to do this is to create a JSON string with the keys sorted alphabetically. This ensures that even if two requests send the same data with a different key order (`{ "quantity": 100, "vintage": 2020 }` vs `{ "vintage": 2020, "quantity": 100 }`), the resulting string is identical.
2.  **Apply a Cryptographic Hash:** I then feed this canonical string into the **SHA-256 hashing algorithm**.

I chose SHA-256 because it's a standard, one-way hashing function with an extremely low probability of collision. This process guarantees that identical record data will always produce the exact same ID, making the `POST /records` endpoint idempotent by design.

---

### Why did you use an event log instead of updating the record directly?

I opted for an immutable event log instead of updating a record's `status` field directly for two primary reasons: **auditability** and **transparency**.

In a system that tracks valuable assets like carbon credits, simply changing a status from `ACTIVE` to `RETIRED` is destructive—it erases the previous state. You lose the crucial "when" and "how" of that change.

The event sourcing pattern provides a complete, auditable history of every record. It's like a bank ledger; you don't erase a previous balance, you add a new transaction line. This approach gives us:
* **A full audit trail:** We can see exactly when a credit was created and when it was retired.
* **Easier debugging:** We can reconstruct the state of any record at any point in time.
* **Data integrity:** It prevents accidental data loss and makes the system's behavior transparent and trustworthy.

---

### If two people tried to retire the same credit at the same time, what would break?

In the current implementation, this scenario would expose a **race condition**, which could seriously compromise the integrity of the ledger.

Here’s how it would fail:
1.  **Request A** reads the record for credit `xyz` and checks its events. It finds no "RETIRED" event.
2.  Simultaneously, **Request B** also reads the record for credit `xyz` and sees the exact same thing—no "RETIRED" event.
3.  **Request A** proceeds to create a new `RETIRED` event and commits it to the database.
4.  **Request B**, unaware of Request A's action, also proceeds to create a `RETIRED` event and commits it.

The result is that **two `RETIRED` events** would be written to the database for the same credit. This is effectively a "double spend" and would mean the system has failed to enforce the core business rule that a credit can only be retired once.

---

### How would you fix it?

To prevent this race condition, I would implement concurrency controls at the database level, as it's the ultimate source of truth. Here are two effective solutions:

**1. Unique Partial Index / Constraint (My Preferred Solution)**

The most robust and declarative fix is to enforce the business rule directly in the database schema. I would add a **unique constraint** on the `events` table for the columns `(record_id, event_type)` *only where* `event_type = 'RETIRED'`.

* **How it works:** The first `RETIRED` event for a given `record_id` would be inserted successfully. When the second, concurrent transaction tries to commit its `RETIRED` event for the same `record_id`, the database would reject it with a unique constraint violation. My application code would then catch this error and return an appropriate `409 Conflict` response, indicating that the credit has already been retired.

**2. Pessimistic Locking (`SELECT ... FOR UPDATE`)**

Another strong approach is to use a row-level lock. When handling a request to `/records/{id}/retire`, I would change the initial database read to:

```sql
SELECT * FROM records WHERE id = 'xyz' FOR UPDATE;
```

How it works: This statement tells the database to lock the selected record row. The first transaction (Request A) acquires the lock. When the second transaction (Request B) tries to run the same SELECT ... FOR UPDATE statement, it will be forced to wait until Request A's transaction is either committed or rolled back. By the time Request B acquires the lock and reads the data, it will already see the RETIRED event created by Request A and can abort its own operation.