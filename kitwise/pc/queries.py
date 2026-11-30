"""Cypher for the PC parts graph (``data/pc.rl``).

The graph decides: every verdict, missing part, cheapest fix and unknown comes from these
queries. Python only builds their parameters, applies the verdict precedence and fills the
sentence templates in ``kitwise/pc/engine.py``.

Each requirement query evaluates one motherboard (``$board_id``) and returns one row. Three
id lists describe the build:

- ``$kit_ids``: the usable products in the listings;
- ``$plan_ids``: the kit plus the fixes chosen by earlier requirements, so a later fix fits
  the parts an earlier one adds (the case fix holds the graphics card fix);
- ``$unresolved_kinds``: kinds with an open "ask the seller" mention, which make a missing
  part ``UNKNOWN`` instead of ``MISSING``.
"""

from __future__ import annotations

SCHEMA_STATEMENTS = (
    "CREATE CONSTRAINT product_id IF NOT EXISTS FOR (n:Product) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT brand_id IF NOT EXISTS FOR (n:Brand) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT socket_id IF NOT EXISTS FOR (n:Socket) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT chipset_id IF NOT EXISTS FOR (n:Chipset) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT cpu_generation_id IF NOT EXISTS FOR (n:CpuGeneration) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT memory_type_id IF NOT EXISTS FOR (n:MemoryType) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT form_factor_id IF NOT EXISTS FOR (n:FormFactor) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT psu_form_factor_id IF NOT EXISTS FOR (n:PsuFormFactor) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT storage_interface_id IF NOT EXISTS FOR (n:StorageInterface) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT gpu_chip_id IF NOT EXISTS FOR (n:GpuChip) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT alias_text IF NOT EXISTS FOR (n:Alias) REQUIRE n.text IS UNIQUE",
    "CREATE CONSTRAINT listing_id IF NOT EXISTS FOR (n:Listing) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT unresolved_id IF NOT EXISTS FOR (n:UnresolvedMention) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT kit_id IF NOT EXISTS FOR (n:Kit) REQUIRE n.id IS UNIQUE",
)

KINDS = ("motherboard", "cpu", "memory", "gpu", "storage", "cooler", "case", "psu")
REQUIREMENTS = ("processor", "memory", "graphics", "storage", "cooling", "case", "power")


def _named(rows: str) -> str:
    """Return a ``CREATE (:Label {id, name})`` statement for simple reference nodes."""
    return "UNWIND $rows AS r\nCREATE (:" + rows + " {id: r.id, name: r.name})\n"


CREATE_BRANDS = """// CREATE_BRANDS
UNWIND $rows AS r
CREATE (:Brand {id: r.id, name: r.name, keywords: r.keywords})
"""

CREATE_SOCKETS = """// CREATE_SOCKETS
UNWIND $rows AS r
CREATE (:Socket {id: r.id, name: r.name, keywords: r.keywords})
"""

CREATE_CPU_GENERATIONS = """// CREATE_CPU_GENERATIONS
UNWIND $rows AS r
CREATE (:CpuGeneration {id: r.id, name: r.name, release_year: r.release_year})
"""
CREATE_MEMORY_TYPES = "// CREATE_MEMORY_TYPES\n" + _named("MemoryType")
CREATE_FORM_FACTORS = "// CREATE_FORM_FACTORS\n" + _named("FormFactor")
CREATE_PSU_FORM_FACTORS = "// CREATE_PSU_FORM_FACTORS\n" + _named("PsuFormFactor")
CREATE_STORAGE_INTERFACES = "// CREATE_STORAGE_INTERFACES\n" + _named("StorageInterface")

CREATE_CHIPSETS = """// CREATE_CHIPSETS
UNWIND $rows AS r
MATCH (s:Socket {id: r.socket_id})
CREATE (:Chipset {id: r.id, name: r.name})-[:FOR_SOCKET]->(s)
"""

CREATE_CHIPSET_SUPPORT = """// CREATE_CHIPSET_SUPPORT
UNWIND $rows AS r
MATCH (c:Chipset {id: r.chipset_id}), (g:CpuGeneration {id: r.generation_id})
CREATE (c)-[:SUPPORTS_GENERATION {bios_update: r.bios_update}]->(g)
"""

CREATE_GPU_CHIPS = """// CREATE_GPU_CHIPS
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand})
CREATE (:GpuChip {id: r.id, name: r.name, recommended_psu_w: r.recommended_psu_w, release_year: r.release_year})-[:MADE_BY]->(br)
"""

CREATE_COOLERS = """// CREATE_COOLERS
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand})
CREATE (p:Product:Cooler {id: r.id, kind: 'cooler', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                          generic: false, cooler_type: r.cooler_type, height_mm: r.height_mm,
                          radiator_mm: r.radiator_mm, stock: r.stock})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
WITH p, r
UNWIND r.sockets AS fit
MATCH (s:Socket {id: fit.socket_id})
CREATE (p)-[:FITS_SOCKET {mounting_kit: fit.mounting_kit}]->(s)
"""

CREATE_CPUS = """// CREATE_CPUS
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (s:Socket {id: r.socket_id}), (g:CpuGeneration {id: r.generation_id})
CREATE (p:Product:Cpu {id: r.id, kind: 'cpu', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                       generic: false, integrated_graphics: r.integrated_graphics, tdp_w: r.tdp_w})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:USES_SOCKET]->(s)
CREATE (p)-[:OF_GENERATION]->(g)
WITH p, r
MATCH (c:Cooler {id: r.stock_cooler_id})
CREATE (p)-[:SHIPS_WITH]->(c)
"""

CREATE_MOTHERBOARDS = """// CREATE_MOTHERBOARDS
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (s:Socket {id: r.socket_id}), (c:Chipset {id: r.chipset_id}),
      (f:FormFactor {id: r.form_factor_id}), (m:MemoryType {id: r.memory_type_id})
CREATE (p:Product:Motherboard {id: r.id, kind: 'motherboard', name: r.name,
                               used_price_usd: toFloat(r.used_price_usd), generic: false,
                               memory_slots: r.memory_slots})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:USES_SOCKET]->(s)
CREATE (p)-[:HAS_CHIPSET]->(c)
CREATE (p)-[:HAS_FORM_FACTOR]->(f)
CREATE (p)-[:USES_MEMORY]->(m)
WITH p, r
CALL (p, r) {
  UNWIND r.storage_interface_ids AS interface_id
  MATCH (i:StorageInterface {id: interface_id})
  CREATE (p)-[:HAS_STORAGE_PORT]->(i)
}
CALL (p, r) {
  // A board whose first BIOS already runs a generation its chipset needed an update for.
  UNWIND r.bios_ready_generation_ids AS generation_id
  MATCH (g:CpuGeneration {id: generation_id})
  CREATE (p)-[:BIOS_READY_FOR]->(g)
}
"""

CREATE_MEMORY = """// CREATE_MEMORY
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (t:MemoryType {id: r.memory_type_id})
CREATE (p:Product:Memory {id: r.id, kind: 'memory', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                          generic: r.generic, capacity_gb: r.capacity_gb, modules: r.modules,
                          speed_mts: r.speed_mts})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:IS_MEMORY_TYPE]->(t)
"""

CREATE_GPUS = """// CREATE_GPUS
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (c:GpuChip {id: r.chip_id})
CREATE (p:Product:Gpu {id: r.id, kind: 'gpu', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                       generic: r.generic, length_mm: r.length_mm, recommended_psu_w: r.recommended_psu_w})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:USES_CHIP]->(c)
"""

CREATE_PSUS = """// CREATE_PSUS
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (f:PsuFormFactor {id: r.psu_form_factor_id})
CREATE (p:Product:Psu {id: r.id, kind: 'psu', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                       generic: r.generic, wattage_w: r.wattage_w})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:HAS_PSU_FORM_FACTOR]->(f)
"""

CREATE_CASES = """// CREATE_CASES
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand})
CREATE (p:Product:Case {id: r.id, kind: 'case', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                        generic: false, max_gpu_length_mm: r.max_gpu_length_mm,
                        max_cooler_height_mm: r.max_cooler_height_mm, max_radiator_mm: r.max_radiator_mm})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
WITH p, r
CALL (p, r) {
  UNWIND r.form_factor_ids AS form_factor_id
  MATCH (f:FormFactor {id: form_factor_id})
  CREATE (p)-[:FITS_BOARD]->(f)
}
CALL (p, r) {
  UNWIND r.psu_form_factor_ids AS psu_form_factor_id
  MATCH (f:PsuFormFactor {id: psu_form_factor_id})
  CREATE (p)-[:FITS_PSU]->(f)
}
"""

CREATE_STORAGE = """// CREATE_STORAGE
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand})
CREATE (p:Product:Storage {id: r.id, kind: 'storage', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                           generic: r.generic, capacity_gb: r.capacity_gb, solid_state: r.solid_state})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
WITH p, r
UNWIND r.storage_interface_ids AS interface_id
MATCH (i:StorageInterface {id: interface_id})
CREATE (p)-[:USES_INTERFACE]->(i)
"""

# Variant keywords are not used for PC parts: a DDR4 board must say "DDR4" in its own name
# ("PRO Z690-A WIFI DDR4"), never borrow it from a RAM kit in the same listing.
ALIAS_VOCABULARY = """// ALIAS_VOCABULARY
MATCH (a:Alias)-[:ALIAS_OF]->(p:Product)
WITH a, p ORDER BY p.id
WITH a, collect(p.id) AS product_ids, collect(DISTINCT p.kind) AS kinds, collect(p.generic) AS generic_flags
RETURN a.text AS alias, product_ids, kinds, all(g IN generic_flags WHERE g = true) AS generic,
       [i IN range(1, size(product_ids)) | []] AS mount_keywords
ORDER BY size(a.text) DESC, alias ASC
"""

STOCK_COOLERS = """// STOCK_COOLERS
MATCH (c:Cpu)-[:SHIPS_WITH]->(k:Cooler)
RETURN c.id AS cpu_id, k.id AS cooler_id
ORDER BY cpu_id
"""

SOCKET_KEYWORDS = """// SOCKET_KEYWORDS
MATCH (s:Socket)
UNWIND s.keywords AS keyword
RETURN keyword, s.id AS socket_id
ORDER BY size(keyword) DESC, keyword ASC
"""


def _node(var: str, label: str) -> str:
    return "{name: " + var + ".name, label: '" + label + "'}"


def _segment(nodes: list[tuple[str, str]], rels: list[tuple[str, bool]]) -> str:
    """Return a Cypher map for one evidence segment: ``{nodes: [...], rels: [...]}``."""
    node_text = ", ".join(_node(var, label) for var, label in nodes)
    rel_text = ", ".join(
        "{type: '" + rel_type + "', forward: " + ("true" if forward else "false") + "}"
        for rel_type, forward in rels
    )
    return "{nodes: [" + node_text + "], rels: [" + rel_text + "]}"


def _when(condition: str, *segments: str) -> str:
    return "CASE WHEN " + condition + " THEN [" + ", ".join(segments) + "] ELSE [] END"


def _fix_map(var: str) -> str:
    return (
        "CASE WHEN " + var + " IS NULL THEN null ELSE {product_id: " + var + ".id, name: " + var + ".name, kind: "
        + var + ".kind, used_price_usd: " + var + ".used_price_usd, used_price_low_usd: " + var
        + ".used_price_low_usd, used_price_high_usd: " + var + ".used_price_high_usd, price_basis: " + var
        + ".price_basis} END"
    )


PROCESSOR_REQUIREMENT = """// PROCESSOR_REQUIREMENT
MATCH (b:Motherboard {id: $board_id})-[:USES_SOCKET]->(s:Socket), (b)-[:HAS_CHIPSET]->(ch:Chipset)
CALL (b, s, ch) {
  OPTIONAL MATCH (c:Cpu)-[:USES_SOCKET]->(s)
  WHERE c.id IN $kit_ids
  OPTIONAL MATCH (c)-[:OF_GENERATION]->(g:CpuGeneration)
  OPTIONAL MATCH (ch)-[sup:SUPPORTS_GENERATION]->(g)
  WITH c, g, sup, sup.bios_update AND NOT EXISTS { (b)-[:BIOS_READY_FOR]->(g) } AS needs_update
  WITH c, g, CASE WHEN c IS NULL THEN null WHEN sup IS NULL THEN 'unsupported'
                  WHEN needs_update AND NOT $board_id IN $bios_updated THEN 'bios_update' ELSE 'ok' END AS fit,
       needs_update AND $board_id IN $bios_updated AS bios_said_updated
  RETURN c AS cpu, g AS gen, fit, bios_said_updated
  ORDER BY CASE fit WHEN 'ok' THEN 0 WHEN 'bios_update' THEN 1 ELSE 2 END, c.id
  LIMIT 1
}
CALL (b, s, ch, cpu, fit) {
  OPTIONAL MATCH (x:Cpu)-[:USES_SOCKET]->(s), (x)-[:OF_GENERATION]->(xg:CpuGeneration)<-[sup:SUPPORTS_GENERATION]-(ch)
  WHERE (cpu IS NULL OR fit = 'unsupported') AND (NOT sup.bios_update OR EXISTS { (b)-[:BIOS_READY_FOR]->(xg) })
    AND NOT 'cpu' IN $unresolved_kinds
  RETURN x AS fix
  ORDER BY x.used_price_usd, x.id
  LIMIT 1
}
WITH b, s, ch, cpu, gen, fit, bios_said_updated, fix,
     CASE WHEN fit = 'ok' THEN 'OK'
          WHEN fit = 'bios_update' THEN 'UNKNOWN'
          WHEN fit IS NULL AND 'cpu' IN $unresolved_kinds THEN 'UNKNOWN'
          ELSE 'MISSING' END AS status
RETURN b.id AS board_id, b.name AS board_name, 'processor' AS requirement, status,
       CASE WHEN fit = 'ok' THEN 'kit_item' WHEN fit = 'bios_update' THEN 'bios_update'
            WHEN fit = 'unsupported' THEN 'chipset_unsupported'
            WHEN 'cpu' IN $unresolved_kinds THEN 'unresolved_mention'
            WHEN EXISTS { MATCH (c:Cpu) WHERE c.id IN $kit_ids } THEN 'wrong_socket'
            ELSE 'none_in_kit' END AS reason,
       CASE WHEN bios_said_updated THEN ['bios_updated_per_listing'] ELSE [] END AS caveats,
       cpu.id AS item_id, cpu.name AS item_name, s.name AS socket_name, ch.name AS chipset_name,
       gen.name AS generation_name,
       CASE WHEN status = 'MISSING' THEN """ + _fix_map("fix") + """ ELSE null END AS fix,
       """ + _when(
    "cpu IS NOT NULL",
    _segment([("b", "Motherboard"), ("s", "Socket"), ("cpu", "Cpu")], [("USES_SOCKET", True), ("USES_SOCKET", False)]),
    _segment([("cpu", "Cpu"), ("gen", "CpuGeneration"), ("ch", "Chipset"), ("b", "Motherboard")],
             [("OF_GENERATION", True), ("SUPPORTS_GENERATION", False), ("HAS_CHIPSET", False)]),
) + " + " + _when("cpu IS NULL", _segment([("b", "Motherboard"), ("s", "Socket")], [("USES_SOCKET", True)])) + """ AS evidence
"""

MEMORY_REQUIREMENT = """// MEMORY_REQUIREMENT
MATCH (b:Motherboard {id: $board_id})-[:USES_MEMORY]->(t:MemoryType)
CALL (t) {
  OPTIONAL MATCH (m:Memory)-[:IS_MEMORY_TYPE]->(t)
  WHERE m.id IN $kit_ids
  WITH m ORDER BY m.id
  RETURN collect(m) AS kits
}
WITH b, t, kits, reduce(n = 0, k IN kits | n + coalesce(k.modules, 0)) AS modules
CALL (b, t, kits) {
  OPTIONAL MATCH (x:Memory)-[:IS_MEMORY_TYPE]->(t)
  WHERE size(kits) = 0 AND NOT x.generic AND x.modules <= b.memory_slots AND NOT 'memory' IN $unresolved_kinds
  RETURN x AS fix
  ORDER BY x.used_price_usd, x.id
  LIMIT 1
}
WITH b, t, kits, modules, fix, CASE WHEN modules > b.memory_slots THEN ['too_many_modules'] ELSE [] END AS caveats
WITH b, t, kits, modules, fix, caveats,
     CASE WHEN size(kits) > 0 AND size(caveats) = 0 THEN 'OK'
          WHEN size(kits) > 0 THEN 'WARN'
          WHEN 'memory' IN $unresolved_kinds THEN 'UNKNOWN'
          ELSE 'MISSING' END AS status
RETURN b.id AS board_id, b.name AS board_name, 'memory' AS requirement, status,
       CASE WHEN size(kits) > 0 THEN 'kit_item'
            WHEN 'memory' IN $unresolved_kinds THEN 'unresolved_mention'
            WHEN EXISTS { MATCH (m:Memory) WHERE m.id IN $kit_ids } THEN 'wrong_memory_type'
            ELSE 'none_in_kit' END AS reason,
       caveats, kits[0].id AS item_id, kits[0].name AS item_name, [k IN kits | k.name] AS item_names,
       t.name AS memory_type_name, modules, b.memory_slots AS memory_slots,
       CASE WHEN status = 'MISSING' THEN """ + _fix_map("fix") + """ ELSE null END AS fix,
       [k IN kits | """ + _segment([("b", "Motherboard"), ("t", "MemoryType"), ("k", "Memory")],
                                   [("USES_MEMORY", True), ("IS_MEMORY_TYPE", False)]) + """]
       + """ + _when("size(kits) = 0", _segment([("b", "Motherboard"), ("t", "MemoryType")], [("USES_MEMORY", True)])) + """ AS evidence
"""

GRAPHICS_REQUIREMENT = """// GRAPHICS_REQUIREMENT
MATCH (b:Motherboard {id: $board_id})-[:USES_SOCKET]->(s:Socket)
CALL () {
  OPTIONAL MATCH (g:Gpu)-[:USES_CHIP]->(chip:GpuChip)
  WHERE g.id IN $kit_ids
  RETURN g, chip ORDER BY g.id LIMIT 1
}
CALL (s) {
  OPTIONAL MATCH (c:Cpu)-[:USES_SOCKET]->(s)
  WHERE c.id IN $plan_ids AND c.integrated_graphics
  RETURN c AS igpu_cpu ORDER BY c.id LIMIT 1
}
CALL (g, igpu_cpu) {
  OPTIONAL MATCH (x:Gpu)-[:USES_CHIP]->(xc:GpuChip)
  WHERE g IS NULL AND igpu_cpu IS NULL AND x.length_mm IS NOT NULL AND NOT 'gpu' IN $unresolved_kinds
    AND (NOT EXISTS { MATCH (k:Case) WHERE k.id IN $kit_ids }
         OR EXISTS { MATCH (k:Case) WHERE k.id IN $kit_ids AND k.max_gpu_length_mm >= x.length_mm })
    AND (NOT EXISTS { MATCH (p:Psu) WHERE p.id IN $kit_ids }
         OR EXISTS { MATCH (p:Psu) WHERE p.id IN $kit_ids AND p.wattage_w >= x.recommended_psu_w })
  // The cheapest card from the processor's era: a chip at most a year older than the processor's
  // generation. An older card is suggested only when no card of that era fits.
  WITH x, CASE WHEN EXISTS { MATCH (c:Cpu)-[:OF_GENERATION]->(cg:CpuGeneration)
                             WHERE c.id IN $plan_ids AND xc.release_year < cg.release_year - 1 }
               THEN 1 ELSE 0 END AS older
  RETURN x AS fix
  ORDER BY older, x.used_price_usd, x.id
  LIMIT 1
}
WITH b, s, g, chip, igpu_cpu, fix,
     CASE WHEN g IS NOT NULL OR igpu_cpu IS NOT NULL THEN 'OK'
          WHEN 'gpu' IN $unresolved_kinds THEN 'UNKNOWN' ELSE 'MISSING' END AS status
RETURN b.id AS board_id, b.name AS board_name, 'graphics' AS requirement, status,
       CASE WHEN g IS NOT NULL THEN 'kit_item' WHEN igpu_cpu IS NOT NULL THEN 'integrated_graphics'
            WHEN 'gpu' IN $unresolved_kinds THEN 'unresolved_mention'
            WHEN EXISTS { MATCH (c:Cpu)-[:USES_SOCKET]->(s) WHERE c.id IN $plan_ids } THEN 'cpu_without_graphics'
            ELSE 'none_in_kit' END AS reason,
       CASE WHEN g IS NULL AND igpu_cpu IS NOT NULL THEN ['integrated_graphics'] ELSE [] END AS caveats,
       coalesce(g.id, igpu_cpu.id) AS item_id, coalesce(g.name, igpu_cpu.name) AS item_name,
       [(c:Cpu)-[:USES_SOCKET]->(s) WHERE c.id IN $plan_ids | c.name][0] AS cpu_name,
       CASE WHEN status = 'MISSING' THEN """ + _fix_map("fix") + """ ELSE null END AS fix,
       """ + _when("g IS NOT NULL", _segment([("g", "Gpu"), ("chip", "GpuChip")], [("USES_CHIP", True)])) + """
       + """ + _when("g IS NULL AND igpu_cpu IS NOT NULL",
                     _segment([("b", "Motherboard"), ("s", "Socket"), ("igpu_cpu", "Cpu")],
                              [("USES_SOCKET", True), ("USES_SOCKET", False)])) + """ AS evidence
"""

STORAGE_REQUIREMENT = """// STORAGE_REQUIREMENT
MATCH (b:Motherboard {id: $board_id})
CALL (b) {
  OPTIONAL MATCH (b)-[:HAS_STORAGE_PORT]->(i:StorageInterface)<-[:USES_INTERFACE]-(d:Storage)
  WHERE d.id IN $kit_ids
  RETURN d, i ORDER BY d.generic, d.id LIMIT 1
}
CALL (b, d) {
  OPTIONAL MATCH (b)-[:HAS_STORAGE_PORT]->(:StorageInterface)<-[:USES_INTERFACE]-(x:Storage)
  WHERE d IS NULL AND NOT x.generic AND x.solid_state AND NOT 'storage' IN $unresolved_kinds
  RETURN x AS fix
  ORDER BY x.used_price_usd, x.id
  LIMIT 1
}
WITH b, d, i, fix,
     CASE WHEN d IS NOT NULL THEN 'OK' WHEN 'storage' IN $unresolved_kinds THEN 'UNKNOWN' ELSE 'MISSING' END AS status
RETURN b.id AS board_id, b.name AS board_name, 'storage' AS requirement, status,
       CASE WHEN d IS NOT NULL THEN 'kit_item' WHEN 'storage' IN $unresolved_kinds THEN 'unresolved_mention'
            ELSE 'none_in_kit' END AS reason,
       [] AS caveats, d.id AS item_id, d.name AS item_name,
       CASE WHEN status = 'MISSING' THEN """ + _fix_map("fix") + """ ELSE null END AS fix,
       """ + _when("d IS NOT NULL", _segment([("b", "Motherboard"), ("i", "StorageInterface"), ("d", "Storage")],
                                             [("HAS_STORAGE_PORT", True), ("USES_INTERFACE", False)])) + """ AS evidence
"""

COOLING_REQUIREMENT = """// COOLING_REQUIREMENT
MATCH (b:Motherboard {id: $board_id})-[:USES_SOCKET]->(s:Socket)
CALL (s) {
  OPTIONAL MATCH (k:Cooler)-[f:FITS_SOCKET]->(s)
  WHERE k.id IN $kit_ids
  WITH k, f.mounting_kit AND NOT k.id IN $mounting_kit_ids AS needs_kit,
       f.mounting_kit AND k.id IN $mounting_kit_ids AS kit_said_included
  RETURN k AS cooler, needs_kit, kit_said_included
  ORDER BY CASE WHEN needs_kit THEN 1 ELSE 0 END, k.id
  LIMIT 1
}
CALL (s) {
  OPTIONAL MATCH (c:Cpu)-[:USES_SOCKET]->(s), (c)-[:SHIPS_WITH]->(stock:Cooler)
  WHERE c.id IN $kit_ids
  RETURN c AS stock_cpu, stock ORDER BY c.id LIMIT 1
}
CALL (s, cooler) {
  OPTIONAL MATCH (x:Cooler)-[f:FITS_SOCKET]->(s)
  WHERE cooler IS NULL AND NOT x.stock AND NOT f.mounting_kit AND NOT 'cooler' IN $unresolved_kinds
    AND (NOT EXISTS { MATCH (k:Case) WHERE k.id IN $kit_ids }
         OR (x.cooler_type = 'air' AND EXISTS { MATCH (k:Case) WHERE k.id IN $kit_ids AND k.max_cooler_height_mm >= x.height_mm })
         OR (x.cooler_type = 'aio' AND EXISTS { MATCH (k:Case) WHERE k.id IN $kit_ids AND k.max_radiator_mm >= x.radiator_mm }))
  RETURN x AS fix
  ORDER BY x.used_price_usd, x.id
  LIMIT 1
}
WITH b, s, cooler, needs_kit, kit_said_included, stock_cpu, stock, fix,
     CASE WHEN cooler IS NOT NULL AND NOT needs_kit THEN 'OK'
          WHEN cooler IS NOT NULL THEN 'UNKNOWN'
          WHEN 'cooler' IN $unresolved_kinds THEN 'UNKNOWN'
          ELSE 'MISSING' END AS status
RETURN b.id AS board_id, b.name AS board_name, 'cooling' AS requirement, status,
       CASE WHEN cooler IS NOT NULL AND NOT needs_kit THEN 'kit_item'
            WHEN cooler IS NOT NULL THEN 'mounting_kit'
            WHEN 'cooler' IN $unresolved_kinds THEN 'unresolved_mention'
            WHEN stock_cpu IS NOT NULL THEN 'stock_cooler_not_listed'
            WHEN EXISTS { MATCH (k:Cooler) WHERE k.id IN $kit_ids } THEN 'wrong_socket'
            ELSE 'none_in_kit' END AS reason,
       CASE WHEN kit_said_included THEN ['mounting_kit_per_listing'] ELSE [] END AS caveats,
       cooler.id AS item_id, cooler.name AS item_name, s.name AS socket_name,
       stock_cpu.name AS stock_cpu_name, stock.name AS stock_cooler_name,
       CASE WHEN status = 'MISSING' THEN """ + _fix_map("fix") + """ ELSE null END AS fix,
       """ + _when("cooler IS NOT NULL", _segment([("cooler", "Cooler"), ("s", "Socket"), ("b", "Motherboard")],
                                                  [("FITS_SOCKET", True), ("USES_SOCKET", False)])) + """
       + """ + _when("cooler IS NULL AND stock_cpu IS NOT NULL",
                     _segment([("stock_cpu", "Cpu"), ("stock", "Cooler")], [("SHIPS_WITH", True)])) + """ AS evidence
"""

CASE_REQUIREMENT = """// CASE_REQUIREMENT
MATCH (b:Motherboard {id: $board_id})-[:HAS_FORM_FACTOR]->(ff:FormFactor), (b)-[:USES_SOCKET]->(s:Socket)
CALL () {
  OPTIONAL MATCH (g:Gpu)
  WHERE g.id IN $plan_ids
  RETURN g ORDER BY coalesce(g.length_mm, 9999) DESC, g.id LIMIT 1
}
CALL (s) {
  OPTIONAL MATCH (k:Cooler)-[:FITS_SOCKET]->(s)
  WHERE k.id IN $plan_ids
  RETURN k ORDER BY coalesce(k.height_mm, 0) DESC, coalesce(k.radiator_mm, 0) DESC, k.id LIMIT 1
}
CALL () {
  OPTIONAL MATCH (p:Psu)-[:HAS_PSU_FORM_FACTOR]->(pf:PsuFormFactor)
  WHERE p.id IN $plan_ids
  RETURN p, pf ORDER BY p.wattage_w DESC, p.id LIMIT 1
}
CALL (ff, g, k, pf) {
  OPTIONAL MATCH (c:Case)
  WHERE c.id IN $kit_ids
  WITH c, [x IN [
         CASE WHEN NOT EXISTS { (c)-[:FITS_BOARD]->(ff) } THEN 'board_too_big' END,
         CASE WHEN g.length_mm > c.max_gpu_length_mm THEN 'gpu_too_long' END,
         CASE WHEN k.cooler_type = 'air' AND k.height_mm > c.max_cooler_height_mm THEN 'cooler_too_tall' END,
         CASE WHEN k.cooler_type = 'aio' AND k.radiator_mm > c.max_radiator_mm THEN 'radiator_too_big' END,
         CASE WHEN pf IS NOT NULL AND NOT EXISTS { (c)-[:FITS_PSU]->(pf) } THEN 'psu_wrong_size' END
       ] WHERE x IS NOT NULL AND c IS NOT NULL] AS conflicts
  RETURN c AS kit_case, conflicts ORDER BY size(conflicts), c.id LIMIT 1
}
WITH b, ff, g, k, p, pf, kit_case, conflicts,
     [x IN [CASE WHEN g IS NOT NULL AND g.length_mm IS NULL THEN 'gpu_length_unknown' END,
            CASE WHEN k.cooler_type = 'aio' AND kit_case.max_radiator_mm IS NULL THEN 'radiator_fit_unknown' END]
      WHERE x IS NOT NULL AND kit_case IS NOT NULL] AS unsure
CALL (ff, g, k, pf, kit_case, conflicts) {
  OPTIONAL MATCH (x:Case)-[:FITS_BOARD]->(ff)
  WHERE (kit_case IS NULL OR size(conflicts) > 0) AND NOT 'case' IN $unresolved_kinds
    AND (g IS NULL OR g.length_mm IS NULL OR x.max_gpu_length_mm >= g.length_mm)
    AND (k IS NULL OR (k.cooler_type = 'air' AND x.max_cooler_height_mm >= k.height_mm)
         OR (k.cooler_type = 'aio' AND x.max_radiator_mm >= k.radiator_mm))
    AND (pf IS NULL OR EXISTS { (x)-[:FITS_PSU]->(pf) })
  RETURN x AS fix
  ORDER BY x.used_price_usd, x.id
  LIMIT 1
}
WITH b, ff, g, k, p, pf, kit_case, conflicts, unsure, fix,
     CASE WHEN kit_case IS NULL AND 'case' IN $unresolved_kinds THEN 'UNKNOWN'
          WHEN kit_case IS NULL OR size(conflicts) > 0 THEN 'MISSING'
          WHEN 'gpu_length_unknown' IN unsure THEN 'UNKNOWN'
          WHEN size(unsure) > 0 THEN 'WARN'
          ELSE 'OK' END AS status
RETURN b.id AS board_id, b.name AS board_name, 'case' AS requirement, status,
       CASE WHEN kit_case IS NULL AND 'case' IN $unresolved_kinds THEN 'unresolved_mention'
            WHEN kit_case IS NULL THEN 'none_in_kit'
            WHEN size(conflicts) > 0 THEN conflicts[0]
            WHEN size(unsure) > 0 THEN unsure[0]
            ELSE 'kit_item' END AS reason,
       CASE WHEN status = 'WARN' THEN unsure ELSE [] END AS caveats, conflicts,
       kit_case.id AS item_id, kit_case.name AS item_name, ff.name AS form_factor_name,
       g.id AS gpu_id, g.name AS gpu_name, [(g)-[:USES_CHIP]->(chip:GpuChip) | chip.name][0] AS gpu_chip_name,
       g.length_mm AS gpu_length_mm, kit_case.max_gpu_length_mm AS max_gpu_length_mm,
       k.name AS cooler_name, k.height_mm AS cooler_height_mm, kit_case.max_cooler_height_mm AS max_cooler_height_mm,
       k.radiator_mm AS radiator_mm, kit_case.max_radiator_mm AS max_radiator_mm,
       p.name AS psu_name, pf.name AS psu_form_factor_name,
       CASE WHEN status = 'MISSING' THEN """ + _fix_map("fix") + """ ELSE null END AS fix,
       """ + _when("kit_case IS NOT NULL AND EXISTS { (kit_case)-[:FITS_BOARD]->(ff) }",
                   _segment([("b", "Motherboard"), ("ff", "FormFactor"), ("kit_case", "Case")],
                            [("HAS_FORM_FACTOR", True), ("FITS_BOARD", False)])) + """
       + """ + _when("kit_case IS NULL OR NOT EXISTS { (kit_case)-[:FITS_BOARD]->(ff) }",
                     _segment([("b", "Motherboard"), ("ff", "FormFactor")], [("HAS_FORM_FACTOR", True)])) + """ AS evidence
"""

POWER_REQUIREMENT = """// POWER_REQUIREMENT
MATCH (b:Motherboard {id: $board_id})
CALL () {
  OPTIONAL MATCH (g:Gpu)-[:USES_CHIP]->(chip:GpuChip)
  WHERE g.id IN $plan_ids
  RETURN g, chip ORDER BY g.recommended_psu_w DESC, g.id LIMIT 1
}
CALL () {
  OPTIONAL MATCH (p:Psu)
  WHERE p.id IN $kit_ids
  RETURN p ORDER BY p.wattage_w DESC, p.id LIMIT 1
}
CALL () {
  OPTIONAL MATCH (c:Case)
  WHERE c.id IN $plan_ids
  RETURN c ORDER BY c.id LIMIT 1
}
WITH b, g, chip, p, c, coalesce(g.recommended_psu_w, 0) AS needed_w
CALL (p, c, needed_w) {
  OPTIONAL MATCH (x:Psu)
  WHERE (p IS NULL OR p.wattage_w < needed_w) AND NOT x.generic AND x.wattage_w >= needed_w
    AND NOT 'psu' IN $unresolved_kinds
    AND (c IS NULL OR EXISTS { (x)-[:HAS_PSU_FORM_FACTOR]->(:PsuFormFactor)<-[:FITS_PSU]-(c) })
  RETURN x AS fix
  ORDER BY x.used_price_usd, x.wattage_w, x.id
  LIMIT 1
}
WITH b, g, chip, p, c, needed_w, fix,
     CASE WHEN p IS NOT NULL AND p.wattage_w >= needed_w THEN 'OK'
          WHEN p IS NULL AND 'psu' IN $unresolved_kinds THEN 'UNKNOWN'
          ELSE 'MISSING' END AS status
RETURN b.id AS board_id, b.name AS board_name, 'power' AS requirement, status,
       CASE WHEN p IS NOT NULL AND p.wattage_w >= needed_w THEN 'kit_item'
            WHEN p IS NOT NULL THEN 'underpowered'
            WHEN 'psu' IN $unresolved_kinds THEN 'unresolved_mention'
            ELSE 'none_in_kit' END AS reason,
       [] AS caveats, p.id AS item_id, p.name AS item_name, p.wattage_w AS wattage_w, needed_w,
       g.name AS gpu_name, chip.name AS chip_name,
       CASE WHEN status = 'MISSING' THEN """ + _fix_map("fix") + """ ELSE null END AS fix,
       """ + _when("g IS NOT NULL", _segment([("g", "Gpu"), ("chip", "GpuChip")], [("USES_CHIP", True)])) + """ AS evidence
"""

REQUIREMENT_QUERIES = {
    "processor": PROCESSOR_REQUIREMENT,
    "memory": MEMORY_REQUIREMENT,
    "graphics": GRAPHICS_REQUIREMENT,
    "storage": STORAGE_REQUIREMENT,
    "cooling": COOLING_REQUIREMENT,
    "case": CASE_REQUIREMENT,
    "power": POWER_REQUIREMENT,
}

INCOMPATIBLE_ITEMS = """// INCOMPATIBLE_ITEMS   (a listed part that no motherboard in the kit can use)
UNWIND $kit_ids AS product_id
MATCH (p:Product {id: product_id})
WHERE p.kind IN ['cpu', 'memory', 'cooler', 'case', 'psu']
WITH p,
  CASE p.kind
    WHEN 'cpu' THEN
      CASE WHEN NOT EXISTS { MATCH (p)-[:USES_SOCKET]->(:Socket)<-[:USES_SOCKET]-(b:Motherboard) WHERE b.id IN $board_ids }
           THEN 'wrong_socket'
           WHEN NOT EXISTS { MATCH (p)-[:OF_GENERATION]->(:CpuGeneration)<-[:SUPPORTS_GENERATION]-(:Chipset)<-[:HAS_CHIPSET]-(b:Motherboard)
                             WHERE b.id IN $board_ids }
           THEN 'chipset_unsupported' END
    WHEN 'memory' THEN
      CASE WHEN NOT EXISTS { MATCH (p)-[:IS_MEMORY_TYPE]->(:MemoryType)<-[:USES_MEMORY]-(b:Motherboard) WHERE b.id IN $board_ids }
           THEN 'wrong_memory_type' END
    WHEN 'cooler' THEN
      CASE WHEN NOT EXISTS { MATCH (p)-[:FITS_SOCKET]->(:Socket)<-[:USES_SOCKET]-(b:Motherboard) WHERE b.id IN $board_ids }
           THEN 'wrong_socket' END
    WHEN 'case' THEN
      CASE WHEN NOT EXISTS { MATCH (p)-[:FITS_BOARD]->(:FormFactor)<-[:HAS_FORM_FACTOR]-(b:Motherboard) WHERE b.id IN $board_ids }
           THEN 'board_too_big' END
    WHEN 'psu' THEN
      CASE WHEN EXISTS { MATCH (c:Case) WHERE c.id IN $kit_ids }
            AND NOT EXISTS { MATCH (p)-[:HAS_PSU_FORM_FACTOR]->(:PsuFormFactor)<-[:FITS_PSU]-(c:Case) WHERE c.id IN $kit_ids }
           THEN 'psu_wrong_size' END
  END AS problem
WHERE problem IS NOT NULL
RETURN p.id AS product_id, p.name AS name, p.kind AS kind, problem,
       [(p)-[r:USES_SOCKET|IS_MEMORY_TYPE|FITS_SOCKET|FITS_BOARD|HAS_PSU_FORM_FACTOR|OF_GENERATION]->(x) |
          {nodes: [{name: p.name, label: labels(p)[-1]}, {name: x.name, label: labels(x)[-1]}],
           rels: [{type: type(r), forward: true}]}] AS evidence,
       [(p)-[:USES_SOCKET|IS_MEMORY_TYPE|HAS_PSU_FORM_FACTOR]->(x) | x.name][0] AS item_spec,
       COLLECT { MATCH (b:Motherboard)-[:USES_SOCKET]->(x:Socket) WHERE b.id IN $board_ids RETURN x.name } AS board_sockets,
       COLLECT { MATCH (b:Motherboard)-[:USES_MEMORY]->(x:MemoryType) WHERE b.id IN $board_ids RETURN x.name } AS board_memory,
       COLLECT { MATCH (b:Motherboard)-[:HAS_FORM_FACTOR]->(x:FormFactor) WHERE b.id IN $board_ids RETURN x.name }
         AS board_form_factors,
       COLLECT { MATCH (b:Motherboard)-[:HAS_CHIPSET]->(x:Chipset) WHERE b.id IN $board_ids RETURN x.name } AS board_chipsets
ORDER BY product_id
"""

BOARD_SUGGESTIONS = """// BOARD_SUGGESTIONS   (no motherboard in the kit: the cheapest boards that fit every listed part)
MATCH (b:Motherboard)-[:USES_SOCKET]->(s:Socket), (b)-[:HAS_CHIPSET]->(ch:Chipset),
      (b)-[:USES_MEMORY]->(t:MemoryType), (b)-[:HAS_FORM_FACTOR]->(ff:FormFactor)
WITH b, s, ch, t, ff,
     COLLECT { MATCH (c:Cpu) WHERE c.id IN $kit_ids RETURN c } AS cpus,
     COLLECT { MATCH (m:Memory) WHERE m.id IN $kit_ids RETURN m } AS kits,
     COLLECT { MATCH (k:Cooler) WHERE k.id IN $kit_ids RETURN k } AS coolers,
     COLLECT { MATCH (c:Case) WHERE c.id IN $kit_ids RETURN c } AS cases
WHERE size(cpus) + size(kits) + size(coolers) + size(cases) > 0
  AND all(c IN cpus WHERE EXISTS {
        MATCH (c)-[:USES_SOCKET]->(s), (c)-[:OF_GENERATION]->(:CpuGeneration)<-[:SUPPORTS_GENERATION]-(ch) })
  AND all(m IN kits WHERE EXISTS { (m)-[:IS_MEMORY_TYPE]->(t) })
  AND all(k IN coolers WHERE EXISTS { (k)-[:FITS_SOCKET]->(s) })
  AND all(c IN cases WHERE EXISTS { (c)-[:FITS_BOARD]->(ff) })
RETURN b.id AS body_id, b.name AS body_name, b.used_price_usd AS used_price_usd,
       b.used_price_low_usd AS used_price_low_usd, b.used_price_high_usd AS used_price_high_usd,
       size(cpus) + size(kits) + size(coolers) + size(cases) AS fitting_parts,
       any(c IN cpus WHERE EXISTS {
         MATCH (c)-[:OF_GENERATION]->(g:CpuGeneration)<-[sup:SUPPORTS_GENERATION]-(ch)
         WHERE sup.bios_update AND NOT EXISTS { (b)-[:BIOS_READY_FOR]->(g) } })
         AS bios_update
ORDER BY bios_update, used_price_usd, body_id
LIMIT 3
"""

KIT_SUBGRAPH = """// KIT_SUBGRAPH   ($items: list<{id, role}>, role 'kit' or 'fix'; node keys are '<Label>:<id>')
UNWIND $items AS item
MATCH (p:Product {id: item.id})
OPTIONAL MATCH (p)-[r:USES_SOCKET|HAS_CHIPSET|OF_GENERATION|USES_MEMORY|IS_MEMORY_TYPE|HAS_FORM_FACTOR|FITS_BOARD|USES_CHIP|HAS_PSU_FORM_FACTOR|FITS_PSU|FITS_SOCKET|HAS_STORAGE_PORT|USES_INTERFACE|BIOS_READY_FOR]->(x)
// A cooler fits four sockets and a case three board sizes: draw only the ones another part of this build uses.
WHERE NOT type(r) IN ['FITS_SOCKET', 'FITS_BOARD', 'FITS_PSU', 'HAS_STORAGE_PORT']
   OR EXISTS { MATCH (q:Product)-->(x) WHERE q.id IN [i IN $items | i.id] AND q <> p }
WITH collect(DISTINCT {key: labels(p)[-1] + ':' + p.id, name: p.name, label: labels(p)[-1], role: item.role}) AS product_nodes,
     collect(DISTINCT CASE WHEN x IS NULL THEN null
                           ELSE {key: labels(x)[-1] + ':' + x.id, name: x.name, label: labels(x)[-1], role: 'reference'} END) AS reference_nodes,
     collect(DISTINCT CASE WHEN x IS NULL THEN null
                           ELSE {source: labels(p)[-1] + ':' + p.id, target: labels(x)[-1] + ':' + x.id, type: type(r)} END) AS product_edges,
     collect(DISTINCT x) AS reference_list
CALL (reference_list) {
  UNWIND reference_list AS a
  MATCH (a)-[r:SUPPORTS_GENERATION]->(b)
  WHERE b IN reference_list
  RETURN collect(DISTINCT {source: labels(a)[-1] + ':' + a.id, target: labels(b)[-1] + ':' + b.id, type: type(r)}) AS reference_edges
}
RETURN product_nodes + reference_nodes AS nodes, product_edges + reference_edges AS edges
"""
