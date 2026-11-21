from __future__ import annotations

SCHEMA_STATEMENTS = (
    "CREATE CONSTRAINT product_id IF NOT EXISTS FOR (n:Product) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT brand_id IF NOT EXISTS FOR (n:Brand) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT mount_id IF NOT EXISTS FOR (n:Mount) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT sensor_format_id IF NOT EXISTS FOR (n:SensorFormat) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT battery_standard_id IF NOT EXISTS FOR (n:BatteryStandard) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT card_format_id IF NOT EXISTS FOR (n:CardFormat) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT speed_class_id IF NOT EXISTS FOR (n:SpeedClass) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT alias_text IF NOT EXISTS FOR (n:Alias) REQUIRE n.text IS UNIQUE",
    "CREATE CONSTRAINT listing_id IF NOT EXISTS FOR (n:Listing) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT unresolved_id IF NOT EXISTS FOR (n:UnresolvedMention) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT kit_id IF NOT EXISTS FOR (n:Kit) REQUIRE n.id IS UNIQUE",
)

CREATE_BRANDS = """// CREATE_BRANDS
UNWIND $rows AS r
CREATE (:Brand {id: r.id, name: r.name, keywords: r.keywords})
"""

CREATE_MOUNTS = """// CREATE_MOUNTS
UNWIND $rows AS r
CREATE (:Mount {id: r.id, name: r.name, keywords: r.keywords})
"""

CREATE_SENSOR_FORMATS = """// CREATE_SENSOR_FORMATS
UNWIND $rows AS r
CREATE (:SensorFormat {id: r.id, name: r.name})
"""

CREATE_IMAGE_CIRCLE_COVERS = """// CREATE_IMAGE_CIRCLE_COVERS
UNWIND $pairs AS pair
MATCH (a:SensorFormat {id: pair[0]}), (b:SensorFormat {id: pair[1]})
CREATE (a)-[:IMAGE_CIRCLE_COVERS]->(b)
"""

CREATE_BATTERY_STANDARDS = """// CREATE_BATTERY_STANDARDS
UNWIND $rows AS r
CREATE (:BatteryStandard {id: r.id, name: r.name})
"""

CREATE_CARD_FORMATS = """// CREATE_CARD_FORMATS
UNWIND $rows AS r
CREATE (:CardFormat {id: r.id, name: r.name})
"""

CREATE_SPEED_CLASSES = """// CREATE_SPEED_CLASSES
UNWIND $rows AS r
CREATE (:SpeedClass {id: r.id, name: r.name})
"""

CREATE_SPEED_CLASS_MEETS = """// CREATE_SPEED_CLASS_MEETS
UNWIND $pairs AS pair
MATCH (a:SpeedClass {id: pair[0]}), (b:SpeedClass {id: pair[1]})
CREATE (a)-[:MEETS]->(b)
"""

CREATE_BODIES = """// CREATE_BODIES
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (m:Mount {id: r.mount}), (s:SensorFormat {id: r.sensor}),
      (bs:BatteryStandard {id: r.battery})
CREATE (p:Product:Body {id: r.id, kind: 'body', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                        generic: false, usb_charging: r.usb_charging})
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:HAS_MOUNT]->(m)
CREATE (p)-[:HAS_SENSOR]->(s)
CREATE (p)-[:USES_BATTERY]->(bs)
WITH p, r
UNWIND r.cards AS card_format_id
MATCH (cf:CardFormat {id: card_format_id})
CREATE (p)-[:ACCEPTS_CARD]->(cf)
"""

CREATE_BODY_4K_NEEDS = """// CREATE_BODY_4K_NEEDS
UNWIND $rows AS r
WITH r WHERE r.sd_4k_min IS NOT NULL
MATCH (b:Body {id: r.id}), (s:SpeedClass {id: r.sd_4k_min})
CREATE (b)-[:NEEDS_FOR_4K]->(s)
"""

CREATE_LENSES = """// CREATE_LENSES
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (m:Mount {id: r.mount}), (s:SensorFormat {id: r.covers})
CREATE (p:Product:Lens {id: r.id, kind: 'lens', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                        generic: false, focus_motor: r.focus_motor})
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:HAS_MOUNT]->(m)
CREATE (p)-[:COVERS]->(s)
"""

CREATE_ADAPTERS = """// CREATE_ADAPTERS
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (bm:Mount {id: r.body_mount})
CREATE (p:Product:Adapter {id: r.id, kind: 'adapter', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                           generic: false, af_support: r.af_support})
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:FITS_BODY_MOUNT]->(bm)
WITH p, r
UNWIND r.lens_mounts AS lens_mount_id
MATCH (lm:Mount {id: lens_mount_id})
CREATE (p)-[:ACCEPTS_LENS_MOUNT]->(lm)
"""

CREATE_BATTERIES = """// CREATE_BATTERIES
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (bs:BatteryStandard {id: r.standard})
CREATE (p:Product:Battery {id: r.id, kind: 'battery', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                           generic: false})
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:IS_STANDARD]->(bs)
"""

CREATE_CHARGERS = """// CREATE_CHARGERS
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (bs:BatteryStandard {id: r.charges})
CREATE (p:Product:Charger {id: r.id, kind: 'charger', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                           generic: false})
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:CHARGES]->(bs)
"""

CREATE_MEMORY_CARDS = """// CREATE_MEMORY_CARDS
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (cf:CardFormat {id: r.format})
CREATE (p:Product:MemoryCard {id: r.id, kind: 'memory_card', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                              generic: r.generic})
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:IS_FORMAT]->(cf)
"""

CREATE_CARD_RATINGS = """// CREATE_CARD_RATINGS
UNWIND $rows AS r
WITH r WHERE r.speed_class IS NOT NULL
MATCH (m:MemoryCard {id: r.id}), (s:SpeedClass {id: r.speed_class})
CREATE (m)-[:RATED]->(s)
"""

CREATE_ALIASES = """// CREATE_ALIASES
UNWIND $rows AS r
MERGE (a:Alias {text: r.text})
WITH a, r
MATCH (p:Product {id: r.product_id})
CREATE (a)-[:ALIAS_OF]->(p)
"""

CREATE_LISTINGS = """// CREATE_LISTINGS
UNWIND $rows AS r
CREATE (:Listing {id: r.id, title: r.title, raw_text: r.raw_text, price_usd: r.price_usd,
                  parser: r.parser, source: r.source, excluded: r.excluded})
"""

CREATE_OFFERS = """// CREATE_OFFERS
UNWIND $rows AS r
MATCH (l:Listing {id: r.listing_id}), (p:Product {id: r.product_id})
CREATE (l)-[:OFFERS {position: r.position, includes: r.includes}]->(p)
"""

CREATE_UNRESOLVED = """// CREATE_UNRESOLVED
UNWIND $rows AS r
MATCH (l:Listing {id: r.listing_id})
CREATE (l)-[:HAS_UNRESOLVED]->(u:UnresolvedMention {id: r.id, text: r.text, kind_hint: r.kind_hint,
                                                     reason: r.reason})
WITH u, r
UNWIND r.candidates AS candidate_id
MATCH (c:Product {id: candidate_id})
CREATE (u)-[:CANDIDATE]->(c)
"""

CREATE_SUGGESTIONS = """// CREATE_SUGGESTIONS
UNWIND $rows AS r
MATCH (u:UnresolvedMention {id: r.unresolved_id}), (p:Product {id: r.product_id})
CREATE (u)-[:SUGGESTED {rank: r.rank}]->(p)
"""

CREATE_KITS = """// CREATE_KITS
UNWIND $rows AS r
CREATE (k:Kit {id: r.id, name: r.name, blurb: r.blurb})
WITH k, r
UNWIND range(0, size(r.listing_ids) - 1) AS i
MATCH (l:Listing {id: r.listing_ids[i]})
CREATE (k)-[:INCLUDES {position: i}]->(l)
"""

STATS_LABELS = """// STATS_LABELS
MATCH (n)
UNWIND labels(n) AS label
RETURN label, count(*) AS nodes
ORDER BY label
"""

STATS_RELATIONSHIPS = """// STATS_RELATIONSHIPS
MATCH ()-[r]->()
RETURN type(r) AS type, count(*) AS relationships
ORDER BY type
"""

STATS_TOTALS = """// STATS_TOTALS
CALL () { MATCH (n) RETURN count(n) AS nodes }
CALL () { MATCH ()-[r]->() RETURN count(r) AS relationships }
RETURN nodes, relationships
"""

FINGERPRINT_NODES = """// FINGERPRINT_NODES
MATCH (n)
RETURN labels(n) AS labels, properties(n) AS props
"""

FINGERPRINT_RELATIONSHIPS = """// FINGERPRINT_RELATIONSHIPS
MATCH (a)-[r]->(b)
RETURN coalesce(a.id, a.text) AS from_key, type(r) AS type, properties(r) AS props, coalesce(b.id, b.text) AS to_key
"""

ALIAS_VOCABULARY = """// ALIAS_VOCABULARY
MATCH (a:Alias)-[:ALIAS_OF]->(p:Product)
OPTIONAL MATCH (p)-[:HAS_MOUNT]->(m:Mount)
WITH a, p, coalesce(m.keywords, []) AS mount_keywords
ORDER BY p.id
WITH a, collect(p.id) AS product_ids, collect(DISTINCT p.kind) AS kinds,
     collect(p.generic) AS generic_flags, collect(mount_keywords) AS mount_keywords
RETURN a.text AS alias, product_ids, kinds, all(g IN generic_flags WHERE g = true) AS generic, mount_keywords
ORDER BY size(a.text) DESC, alias ASC
"""

BRAND_KEYWORDS = """// BRAND_KEYWORDS
MATCH (b:Brand)
UNWIND b.keywords AS keyword
RETURN keyword, b.id AS brand_id
ORDER BY size(keyword) DESC, keyword ASC
"""
