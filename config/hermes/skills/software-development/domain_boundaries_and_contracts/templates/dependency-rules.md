# Dependency rule configs

Copy the block for the stack. Paths assume modules under `src/modules/<name>/` in TS and `app/modules/<name>/` in Python; adjust to the repo.

## dependency-cruiser (JS/TS)

Generate a base with `npx dependency-cruiser --init`, then edit `.dependency-cruiser.js`:

```js
export default {
  forbidden: [
    {
      name: "no-circular",
      severity: "error",
      from: {},
      to: { circular: true },
    },
    // One rule per module: nobody else may reach its internals.
    {
      name: "orders-internals-are-private",
      severity: "error",
      from: { path: "^src/modules/(?!orders($|/))" },
      to: { path: "^src/modules/orders/(internal|domain|application|adapters)/" },
    },
    // Layer rule inside a module: adapters -> application -> domain only.
    {
      name: "domain-has-no-framework",
      severity: "error",
      from: { path: "^src/modules/[^/]+/domain/" },
      to: { path: "(adapters|application)/|node_modules/(react|express|prisma)" },
    },
  ],
}
```

Run: `npx dependency-cruiser src` (fails on violations).

## import-linter (Python)

`.importlinter` at the repo root:

```ini
[importlinter]
root_package = app

[importlinter:contract:layers]
name = Layers point inward
type = layers
layers =
    app.adapters
    app.application
    app.domain

[importlinter:contract:orders-private]
name = Orders internals are private
type = forbidden
source_modules =
    app.modules.billing
forbidden_modules =
    app.modules.orders.internal
```

Use `type = independence` for siblings that must not import each other at all, and `type = protected` to allow internals only from an allow-list. Run: `lint-imports`.

## ArchUnit (JVM)

```java
import com.tngtech.archunit.junit.AnalyzeClasses;
import com.tngtech.archunit.junit.ArchTest;
import com.tngtech.archunit.lang.ArchRule;
import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;
import static com.tngtech.archunit.library.dependencies.SlicesRuleDefinition.slices;

@AnalyzeClasses(packages = "com.example.app")
class ArchitectureTest {

  @ArchTest
  static final ArchRule domain_has_no_infrastructure =
      noClasses().that().resideInAPackage("..domain..")
          .should().dependOnClassesThat().resideInAnyPackage(
              "..adapters..", "org.springframework..", "jakarta.persistence..");

  @ArchTest
  static final ArchRule modules_are_free_of_cycles =
      slices().matching("com.example.app.modules.(*)..").should().beFreeOfCycles();
}
```

## CI gate

```sh
npx dependency-cruiser src    # JS/TS
lint-imports                  # Python
./gradlew test --tests '*ArchitectureTest*'   # JVM
python3 scripts/boundary_scan.py src        # any tree
```

Every command must exit non-zero on a violation; add each to the same job as unit tests so it blocks merge.
