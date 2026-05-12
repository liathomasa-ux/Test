# Refactoring Patterns Reference

Recipes for the three main migration strategies. Read the section that matches your situation.

---

## Strangler Fig

> Build the new alongside the old. Migrate callers one by one. Remove the old when empty.

**When to use:** Module has 2-10 callers, partial test coverage, medium risk.

**Recipe:**

```
1. Create the new module/interface alongside the existing one
   → DON'T delete anything yet
   → New module is empty or has minimal implementation

2. Write tests for the new module (TDD — tests must be RED first)

3. Pick ONE caller (the simplest one). Migrate it to use the new module.
   → Run tests → must pass
   → Commit: refactor(<scope>): migrate <caller> to new <module> — step N/M

4. Repeat step 3 for each caller, one at a time.

5. When zero callers remain on the old module:
   → Delete the old module
   → Run tests → must pass
   → Commit: refactor(<scope>): remove deprecated <old-module>
```

**Example — extracting a domain service from a God controller:**

```
Before:
  UserController.ts  ← 800 lines, handles HTTP + business logic + DB

Step 1: Create UserDomain.ts (empty interface)
Step 2: Write UserDomain tests (RED)
Step 3: Move createUser() from controller to domain, update controller to call domain
Step 4: Move updateUser() — same
Step 5: Move validateUserEmail() — same
Step 6: Controller now only does HTTP, delete business logic from it
Step 7: Tests GREEN throughout
```

---

## Branch by Abstraction

> Introduce an interface. Point all callers at the interface. Build the new implementation behind it. Swap. Remove the old.

**When to use:** Replacing a module with 5+ callers, or changing a shared interface/data model. The interface shields callers from the migration.

**Recipe:**

```
1. Define an interface/protocol/abstract class that captures what callers need
   (not what the current implementation provides — what callers actually need)

2. Make the EXISTING implementation satisfy the interface
   → No behavior change yet — just conformance
   → Run tests → must pass

3. Callers now depend on the interface, not the concrete type
   → Change imports one caller at a time
   → Run tests after each caller change

4. Build the NEW implementation behind the same interface
   → Write tests (TDD)
   → New implementation lives alongside old

5. Swap: point callers to the new implementation
   → Can use feature flags to swap per-caller or globally
   → Run tests after each swap

6. Remove the old implementation
```

**Example — migrating from direct DB calls to a Repository pattern:**

```
Before: controllers call db.query() directly

Step 1: Define IUserRepository interface { findById, save, delete }
Step 2: Create DbUserRepository that wraps db.query() — same behavior
Step 3: Controllers now use IUserRepository (injected)
Step 4: Build InMemoryUserRepository for tests
Step 5: Build new optimized DbUserRepository v2
Step 6: Swap to v2, run tests
Step 7: Delete old db.query() calls
```

---

## Anti-Corruption Layer (ACL)

> When integrating with a messy external system (or legacy internal module), build a translation layer that keeps the mess outside your domain.

**When to use:** You're consuming an external API, a legacy database, or a third-party SDK that has a model you don't want bleeding into your code.

**Recipe:**

```
1. Define your DOMAIN model (what you want to work with internally)
   → This model should make sense to your domain, not to the external system

2. Build a Translator that converts external model → domain model
   → map field names, normalize data types, flatten nested structures

3. All internal code uses domain model only
   → The ACL is the ONLY place that knows about the external model
   → If the external API changes, only the ACL changes

4. Test the ACL in isolation:
   → Input: raw external response
   → Output: clean domain model
   → Edge cases: missing fields, null values, deprecated fields
```

**Example — wrapping a legacy REST API:**

```
External API returns:
  { usr_id: 123, usr_nm: "john", creat_ts: "20231201" }

Domain model:
  { id: 123, username: "john", createdAt: Date }

ACL Translator:
  fromLegacyUser(raw) → User {
    id: raw.usr_id,
    username: raw.usr_nm,
    createdAt: parseDate(raw.creat_ts)  // "20231201" → Date
  }
```

---

## Dependency Inversion (DI)

> High-level modules should not depend on low-level modules. Both should depend on abstractions.

**When to use:** The architecture has "upward" dependencies — business logic imports from infrastructure (DB, HTTP, filesystem), making it impossible to test in isolation.

**Recipe:**

```
Current (bad):
  UserService.ts → imports UserRepository.ts → imports pg (postgres)
  Can't test UserService without a real database.

Target:
  UserService.ts → depends on IUserRepository (interface, no imports)
  DbUserRepository.ts → implements IUserRepository, imports pg
  Test: pass InMemoryUserRepository to UserService

Steps:
  1. Extract interface IUserRepository from UserRepository
  2. UserService constructor takes IUserRepository (not the concrete class)
  3. Wire the concrete implementation at the entry point (main.ts or DI container)
  4. Write UserService tests with InMemoryUserRepository (no DB needed)
```

---

## Move Module (simple extraction)

> Just moving code from one place to another. No new abstractions needed.

**When to use:** A function/class is in the wrong file. Low risk, clear destination.

**Recipe:**

```
1. Copy the code to the new location
2. Update all imports to point to the new location
   → Use your IDE's "Find all references" or: grep -rn "OldModule" src/
3. Run tests — must pass
4. Delete the code from the old location
5. Run tests again — must pass
6. Commit: refactor(<scope>): move <what> from <old> to <new>
```

> ⛔ Don't rename AND move in the same step if the module has many callers. Move first (one commit), rename second (one commit). This makes the git history trackable.

---

## Choosing the right pattern

```
                    ┌─────────────────────────────────┐
                    │ How many callers does the        │
                    │ target module have?              │
                    └───────────┬─────────────────────┘
                                │
              ┌─────────────────┼──────────────────┐
              │ 0-1             │ 2-5              │ 5+
              ▼                 ▼                  ▼
         Big-bang          Strangler Fig    Branch by Abstraction
         (safe)            (incremental)    (interface shield)
```

When in doubt: **Strangler Fig**. It's the safest default for anything non-trivial.
