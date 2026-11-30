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
                        generic: false, usb_charging: r.usb_charging, mount_id: r.mount,
                        screw_drive_af: r.screw_drive_af, af_p: r.af_p})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:HAS_MOUNT]->(m)
CREATE (p)-[:HAS_SENSOR]->(s)
CREATE (p)-[:USES_BATTERY]->(bs)
WITH p, r
UNWIND r.cards AS card_format_id
MATCH (cf:CardFormat {id: card_format_id})
CREATE (p)-[:ACCEPTS_CARD]->(cf)
"""

CREATE_BODY_EXTRA_MOUNTS = """// CREATE_BODY_EXTRA_MOUNTS
UNWIND $rows AS r
UNWIND coalesce(r.also_mounts, []) AS mount_id
MATCH (b:Body {id: r.id}), (m:Mount {id: mount_id})
CREATE (b)-[:HAS_MOUNT]->(m)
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
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:HAS_MOUNT]->(m)
CREATE (p)-[:COVERS]->(s)
"""

CREATE_ADAPTERS = """// CREATE_ADAPTERS
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (bm:Mount {id: r.body_mount})
CREATE (p:Product:Adapter {id: r.id, kind: 'adapter', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                           generic: false, af_support: r.af_support})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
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
                           generic: false, usb_charge: r.usb_charge})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:IS_STANDARD]->(bs)
"""

CREATE_BATTERY_SUPPORT = """// CREATE_BATTERY_SUPPORT
UNWIND $rows AS r
MATCH (b:Body {id: r.body})-[:USES_BATTERY]->(:BatteryStandard)<-[:IS_STANDARD]-(x:Battery {id: r.battery})
CREATE (b)-[:SUPPORTS_BATTERY {level: r.level}]->(x)
"""

CREATE_CHARGERS = """// CREATE_CHARGERS
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (bs:BatteryStandard {id: r.charges})
CREATE (p:Product:Charger {id: r.id, kind: 'charger', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                           generic: false})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
CREATE (p)-[:MADE_BY]->(br)
CREATE (p)-[:CHARGES]->(bs)
"""

CREATE_MEMORY_CARDS = """// CREATE_MEMORY_CARDS
UNWIND $rows AS r
MATCH (br:Brand {id: r.brand}), (cf:CardFormat {id: r.format})
CREATE (p:Product:MemoryCard {id: r.id, kind: 'memory_card', name: r.name, used_price_usd: toFloat(r.used_price_usd),
                              generic: r.generic})
SET p.used_price_low_usd = toFloat(r.used_price_low_usd), p.used_price_high_usd = toFloat(r.used_price_high_usd),
    p.price_basis = r.price_basis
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
WITH a, p, reduce(words = [], keywords IN [(p)-[:HAS_MOUNT]->(m:Mount) | m.keywords] | words + keywords) AS mount_keywords
ORDER BY p.id
WITH a, collect(p.id) AS product_ids, collect(DISTINCT p.kind) AS kinds,
     collect(p.generic) AS generic_flags, collect(mount_keywords) AS mount_keywords
RETURN a.text AS alias, product_ids, kinds, all(g IN generic_flags WHERE g = true) AS generic, mount_keywords
ORDER BY size(a.text) DESC, alias ASC
"""

LENS_SPECS = """// LENS_SPECS   (each lens and body with its mounts: a lens named only by focal length and aperture is read
// as the one catalog lens of that spec that mounts on a camera sold in the same listing)
MATCH (p:Product)-[:HAS_MOUNT]->(m:Mount)
WHERE p.kind IN ['lens', 'body']
WITH p, collect(m.id) AS mounts, collect(m.keywords) AS keyword_lists
RETURN p.id AS product_id, p.kind AS kind, p.name AS name, mounts,
       reduce(words = [], keywords IN keyword_lists | words + keywords) AS mount_keywords
ORDER BY product_id
"""

BRAND_KEYWORDS = """// BRAND_KEYWORDS
MATCH (b:Brand)
UNWIND b.keywords AS keyword
RETURN keyword, b.id AS brand_id
ORDER BY size(keyword) DESC, keyword ASC
"""

LIST_KITS = """// LIST_KITS
MATCH (k:Kit)
RETURN k.id AS kit_id, k.name AS name, k.blurb AS blurb, COUNT { (k)-[:INCLUDES]->(:Listing) } AS listings
ORDER BY kit_id
"""

KIT_LISTINGS = """// KIT_LISTINGS
MATCH (k:Kit {id: $kit_id})-[inc:INCLUDES]->(l:Listing)
CALL (l) {
  OPTIONAL MATCH (l)-[o:OFFERS]->(p:Product)
  WITH o, p ORDER BY o.position
  RETURN collect(CASE WHEN p IS NULL THEN null ELSE {product_id: p.id, includes: o.includes} END) AS offers
}
CALL (l) {
  OPTIONAL MATCH (l)-[:HAS_UNRESOLVED]->(u:UnresolvedMention)
  WITH u ORDER BY u.id
  RETURN collect(CASE WHEN u IS NULL THEN null ELSE {
           id: u.id, text: u.text, kind_hint: u.kind_hint, reason: u.reason,
           candidates: COLLECT { MATCH (u)-[:CANDIDATE]->(c:Product) RETURN c.id ORDER BY c.id },
           suggestions: COLLECT { MATCH (u)-[s:SUGGESTED]->(c:Product) RETURN c.id ORDER BY s.rank }
         } END) AS unresolved
}
RETURN k.name AS kit_name, l.id AS listing_id, l.title AS title, l.raw_text AS raw_text,
       l.price_usd AS price_usd, l.parser AS parser, l.excluded AS excluded, offers, unresolved
ORDER BY inc.position
"""

KIT_PRODUCTS = """// KIT_PRODUCTS
UNWIND range(0, size($product_ids) - 1) AS i
MATCH (p:Product {id: $product_ids[i]})
RETURN p.id AS product_id, p.kind AS kind, p.name AS name, p.used_price_usd AS used_price_usd
ORDER BY i
"""

LENS_REQUIREMENT = """// LENS_REQUIREMENT
UNWIND $body_ids AS body_id
MATCH (b:Body {id: body_id})
CALL (b) {
  OPTIONAL MATCH (l:Lens) WHERE l.id IN $product_ids
  CALL (b, l) {
    OPTIONAL MATCH p = (b)-[:HAS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(l)
    WHERE NOT (l.focus_motor = 'af_p' AND coalesce(b.af_p, 'none') = 'none')
    RETURN p AS direct_path LIMIT 1
  }
  CALL (b, l) {
    OPTIONAL MATCH p = (b)-[:HAS_MOUNT]->(:Mount)<-[:FITS_BODY_MOUNT]-(a:Adapter)-[:ACCEPTS_LENS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(l)
    WHERE a.id IN $product_ids
    RETURN p AS kit_adapter_path, a AS kit_adapter ORDER BY a.id LIMIT 1
  }
  CALL (b, l) {
    OPTIONAL MATCH p = (b)-[:HAS_MOUNT]->(:Mount)<-[:FITS_BODY_MOUNT]-(a:Adapter)-[:ACCEPTS_LENS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(l)
    RETURN p AS catalog_adapter_path, a AS catalog_adapter ORDER BY a.used_price_usd, a.id LIMIT 1
  }
  CALL (b, l) {
    OPTIONAL MATCH p = (l)-[:COVERS]->(:SensorFormat)-[:IMAGE_CIRCLE_COVERS]->(:SensorFormat)<-[:HAS_SENSOR]-(b)
    RETURN p AS coverage_path LIMIT 1
  }
  WITH b, l, direct_path, kit_adapter_path, kit_adapter, catalog_adapter_path, catalog_adapter, coverage_path,
       CASE WHEN direct_path IS NOT NULL THEN 'direct'
            WHEN kit_adapter_path IS NOT NULL THEN 'adapter_in_kit'
            WHEN catalog_adapter_path IS NOT NULL THEN 'adapter_needed'
            ELSE 'none' END AS route
  WITH b, l, route, kit_adapter, catalog_adapter, coverage_path,
       CASE route WHEN 'direct' THEN direct_path
                  WHEN 'adapter_in_kit' THEN kit_adapter_path
                  WHEN 'adapter_needed' THEN catalog_adapter_path
                  ELSE null END AS route_path,
       [c IN [CASE WHEN coverage_path IS NULL THEN 'crop_mode' END,
              CASE WHEN route = 'adapter_in_kit' AND kit_adapter.af_support = 'limited' THEN 'af_limited' END,
              CASE WHEN route = 'direct' AND l.focus_motor = 'af_p' AND b.af_p = 'limited' THEN 'af_p_limited' END,
              CASE WHEN l.focus_motor = 'screw_drive'
                        AND ((route = 'direct' AND coalesce(b.screw_drive_af, false) = false)
                             OR (route = 'adapter_in_kit' AND kit_adapter.af_support = 'in_lens_motor_only'))
                   THEN 'manual_focus_only' END]
        WHERE c IS NOT NULL] AS caveats
  WITH b, l, route, caveats, kit_adapter, catalog_adapter,
       CASE WHEN route IN ['direct', 'adapter_in_kit'] AND size(caveats) = 0 THEN 'OK'
            WHEN route IN ['direct', 'adapter_in_kit'] THEN 'WARN'
            WHEN route = 'adapter_needed' THEN 'NEEDS_ADAPTER'
            ELSE 'INCOMPATIBLE' END AS pair_status,
       CASE WHEN route_path IS NULL THEN [] ELSE [{
              nodes: [n IN nodes(route_path) | {name: n.name, label: labels(n)[-1]}],
              rels: [i IN range(0, size(relationships(route_path)) - 1) |
                     {type: type(relationships(route_path)[i]),
                      forward: startNode(relationships(route_path)[i]) = nodes(route_path)[i]}]
            }] END
       + CASE WHEN coverage_path IS NOT NULL THEN [{
              nodes: [n IN nodes(coverage_path) | {name: n.name, label: labels(n)[-1]}],
              rels: [i IN range(0, size(relationships(coverage_path)) - 1) |
                     {type: type(relationships(coverage_path)[i]),
                      forward: startNode(relationships(coverage_path)[i]) = nodes(coverage_path)[i]}]
            }]
              WHEN l IS NULL THEN []
              ELSE [(l)-[r:COVERS]->(x:SensorFormat) |
                      {nodes: [{name: l.name, label: 'Lens'}, {name: x.name, label: 'SensorFormat'}],
                       rels: [{type: type(r), forward: true}]}]
                 + [(b)-[r:HAS_SENSOR]->(x:SensorFormat) |
                      {nodes: [{name: b.name, label: 'Body'}, {name: x.name, label: 'SensorFormat'}],
                       rels: [{type: type(r), forward: true}]}]
         END AS evidence
  ORDER BY CASE pair_status WHEN 'OK' THEN 0 WHEN 'WARN' THEN 1 WHEN 'NEEDS_ADAPTER' THEN 2 ELSE 3 END, l.id
  RETURN collect(CASE WHEN l IS NULL THEN null ELSE {
           lens_id: l.id, lens_name: l.name, route: route, status: pair_status, caveats: caveats,
           adapter_id: kit_adapter.id, adapter_name: kit_adapter.name,
           needed_adapter_id: CASE WHEN route = 'adapter_needed' THEN catalog_adapter.id END,
           needed_adapter_name: CASE WHEN route = 'adapter_needed' THEN catalog_adapter.name END,
           needed_adapter_price_usd: CASE WHEN route = 'adapter_needed' THEN catalog_adapter.used_price_usd END,
           af_p_blocked: l.focus_motor = 'af_p' AND coalesce(b.af_p, 'none') = 'none'
                         AND EXISTS { (b)-[:HAS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(l) },
           evidence: evidence
         } END) AS pairs
}
WITH b, pairs, [x IN pairs WHERE x.status IN ['OK', 'WARN']] AS usable
RETURN b.id AS body_id, b.name AS body_name,
       [(b)-[:HAS_MOUNT]->(m:Mount) WHERE m.id = b.mount_id | m.name][0] AS mount_name,
       pairs,
       CASE WHEN size([x IN usable WHERE x.status = 'OK']) > 0 THEN 'OK'
            WHEN size(usable) > 0 THEN 'WARN'
            WHEN 'lens' IN $unresolved_kinds THEN 'UNKNOWN'
            WHEN 'adapter' IN $unresolved_kinds AND size([x IN pairs WHERE x.status = 'NEEDS_ADAPTER']) > 0 THEN 'UNKNOWN'
            ELSE 'MISSING' END AS status,
       CASE WHEN size(usable) > 0 THEN usable[0] ELSE null END AS best
ORDER BY body_id
"""

BATTERY_REQUIREMENT = """// BATTERY_REQUIREMENT
UNWIND $body_ids AS body_id
MATCH (b:Body {id: body_id})-[:USES_BATTERY]->(s:BatteryStandard)
WITH b, s, EXISTS { (b)-[:SUPPORTS_BATTERY]->(:Battery) } AS restricted
CALL (b, s, restricted) {
  OPTIONAL MATCH p = (b)-[:USES_BATTERY]->(s)<-[:IS_STANDARD]-(x:Battery)
  WHERE x.id IN $product_ids AND (NOT restricted OR EXISTS { (b)-[:SUPPORTS_BATTERY]->(x) })
  OPTIONAL MATCH (b)-[support:SUPPORTS_BATTERY]->(x)
  RETURN p AS kit_path, x AS kit_item, support.level AS level
  ORDER BY CASE WHEN support.level = 'limited' THEN 1 ELSE 0 END, x.id LIMIT 1
}
WITH b, s, restricted, kit_path, kit_item, level,
     [i IN $included WHERE i.body_id = b.id AND i.kind = 'battery'][0] AS bundled
RETURN b.id AS body_id, b.name AS body_name, s.name AS standard_name,
       kit_item.id AS item_id, kit_item.name AS item_name, bundled IS NOT NULL AS included,
       bundled.listing_id AS bundled_listing_id,
       COLLECT {
         MATCH (b)-[support:SUPPORTS_BATTERY]->(x:Battery)
         RETURN x.name ORDER BY CASE WHEN support.level = 'full' THEN 0 ELSE 1 END, x.name
       } AS supported_models,
       CASE WHEN level = 'limited' THEN 'WARN'
            WHEN kit_item IS NOT NULL THEN 'OK'
            WHEN bundled IS NOT NULL AND NOT restricted THEN 'OK'
            WHEN bundled IS NOT NULL THEN 'UNKNOWN'
            WHEN 'battery' IN $unresolved_kinds THEN 'UNKNOWN'
            ELSE 'MISSING' END AS status,
       CASE WHEN level = 'limited' THEN 'limited_battery'
            WHEN kit_item IS NOT NULL THEN 'kit_item'
            WHEN bundled IS NOT NULL AND restricted THEN 'battery_model_unknown'
            WHEN bundled IS NOT NULL THEN 'included_with_body'
            WHEN 'battery' IN $unresolved_kinds THEN 'unresolved_mention'
            ELSE 'none_in_kit' END AS reason,
       CASE WHEN level IS NOT NULL THEN [{
              nodes: [{name: b.name, label: 'Body'}, {name: kit_item.name, label: 'Battery'}],
              rels: [{type: 'SUPPORTS_BATTERY', forward: true}]
            }]
            WHEN kit_path IS NOT NULL THEN [{
              nodes: [n IN nodes(kit_path) | {name: n.name, label: labels(n)[-1]}],
              rels: [i IN range(0, size(relationships(kit_path)) - 1) |
                     {type: type(relationships(kit_path)[i]),
                      forward: startNode(relationships(kit_path)[i]) = nodes(kit_path)[i]}]
            }]
            ELSE [(b)-[r:USES_BATTERY]->(x:BatteryStandard) |
                    {nodes: [{name: b.name, label: 'Body'}, {name: x.name, label: 'BatteryStandard'}],
                     rels: [{type: type(r), forward: true}]}]
       END AS evidence
ORDER BY body_id
"""

CHARGING_REQUIREMENT = """// CHARGING_REQUIREMENT
UNWIND $body_ids AS body_id
MATCH (b:Body {id: body_id})-[:USES_BATTERY]->(s:BatteryStandard)
CALL (b, s) {
  OPTIONAL MATCH p = (b)-[:USES_BATTERY]->(s)<-[:CHARGES]-(x:Charger)
  WHERE x.id IN $product_ids
  RETURN p AS kit_path, x AS kit_item ORDER BY x.id LIMIT 1
}
WITH b, s, kit_path, kit_item,
     EXISTS { (b)-[:SUPPORTS_BATTERY]->(:Battery) } AND
       NOT EXISTS { MATCH (b)-[:SUPPORTS_BATTERY]->(x:Battery) WHERE x.id IN $product_ids } AS needs_supported_battery,
     size([i IN $included WHERE i.body_id = b.id AND i.kind = 'charger']) > 0 AS included,
     size([i IN $included WHERE i.body_id = b.id AND i.kind = 'battery']) > 0 AS battery_bundled,
     COLLECT { MATCH (s)<-[:IS_STANDARD]-(x:Battery)
               WHERE x.id IN $product_ids
                 AND (NOT EXISTS { (b)-[:SUPPORTS_BATTERY]->(:Battery) } OR EXISTS { (b)-[:SUPPORTS_BATTERY]->(x) })
               RETURN {name: x.name, usb: coalesce(x.usb_charge, true)} ORDER BY x.id } AS kit_batteries
WITH b, s, kit_path, kit_item, needs_supported_battery, included,
     size(kit_batteries) > 0 AND NOT battery_bundled AND all(x IN kit_batteries WHERE x.usb = false) AS usb_blocked,
     [x IN kit_batteries WHERE x.usb = false | x.name][0] AS blocked_battery
RETURN b.id AS body_id, b.name AS body_name, s.name AS standard_name,
       kit_item.id AS item_id, kit_item.name AS item_name, included, b.usb_charging AS usb_charging,
       CASE WHEN usb_blocked THEN blocked_battery END AS usb_blocked_battery,
       CASE WHEN kit_item IS NOT NULL OR included THEN 'OK'
            WHEN b.usb_charging = true AND usb_blocked THEN 'MISSING'
            WHEN b.usb_charging = true THEN 'WARN'
            WHEN 'charger' IN $unresolved_kinds OR b.usb_charging IS NULL THEN 'UNKNOWN'
            ELSE 'MISSING' END AS status,
       CASE WHEN kit_item IS NOT NULL THEN 'kit_item'
            WHEN included THEN 'included_with_body'
            WHEN b.usb_charging = true AND usb_blocked THEN 'battery_not_usb_chargeable'
            WHEN b.usb_charging = true AND needs_supported_battery THEN 'usb_with_supported_battery'
            WHEN b.usb_charging = true THEN 'usb_in_camera_only'
            WHEN 'charger' IN $unresolved_kinds THEN 'unresolved_mention'
            WHEN b.usb_charging IS NULL THEN 'usb_charging_unknown'
            ELSE 'none_in_kit' END AS reason,
       CASE WHEN kit_path IS NOT NULL THEN [{
              nodes: [n IN nodes(kit_path) | {name: n.name, label: labels(n)[-1]}],
              rels: [i IN range(0, size(relationships(kit_path)) - 1) |
                     {type: type(relationships(kit_path)[i]),
                      forward: startNode(relationships(kit_path)[i]) = nodes(kit_path)[i]}]
            }]
            ELSE [(b)-[r:USES_BATTERY]->(x:BatteryStandard) |
                    {nodes: [{name: b.name, label: 'Body'}, {name: x.name, label: 'BatteryStandard'}],
                     rels: [{type: type(r), forward: true}]}]
       END AS evidence
ORDER BY body_id
"""

MEMORY_CARD_REQUIREMENT = """// MEMORY_CARD_REQUIREMENT
UNWIND $body_ids AS body_id
MATCH (b:Body {id: body_id})
OPTIONAL MATCH (b)-[:NEEDS_FOR_4K]->(req:SpeedClass)
CALL (b, req) {
  OPTIONAL MATCH p = (b)-[:ACCEPTS_CARD]->(f:CardFormat)<-[:IS_FORMAT]-(x:MemoryCard)
  WHERE x.id IN $product_ids
  WITH p, x, f,
       CASE WHEN x IS NULL THEN null
            WHEN req IS NULL OR f.id IN ['xqd', 'cfexpress-a', 'cfexpress-b'] THEN 'ok'
            WHEN EXISTS { (x)-[:RATED]->(:SpeedClass)-[:MEETS*0..3]->(req) } THEN 'ok'
            WHEN EXISTS { (x)-[:RATED]->(:SpeedClass) } THEN 'too_slow_for_4k'
            ELSE 'speed_unknown' END AS speed
  RETURN p AS kit_path, x AS kit_item, speed, f.id AS kit_format
  ORDER BY CASE speed WHEN 'ok' THEN 0 WHEN 'speed_unknown' THEN 1 ELSE 2 END, x.id
  LIMIT 1
}
CALL (b, req, kit_item) {
  OPTIONAL MATCH sp = (kit_item)-[:RATED]->(:SpeedClass)-[:MEETS*0..3]->(req)<-[:NEEDS_FOR_4K]-(b)
  RETURN sp AS speed_path LIMIT 1
}
WITH b, req, kit_path, kit_item, speed, kit_format, speed_path,
     [i IN $included WHERE i.body_id = b.id AND i.kind = 'memory_card'][0] AS bundled
WITH b, req, kit_path, kit_item, speed, kit_format, speed_path, bundled,
     CASE WHEN kit_item IS NOT NULL AND speed <> 'ok' THEN [speed] ELSE [] END AS caveats
RETURN b.id AS body_id, b.name AS body_name, kit_item.id AS item_id, kit_item.name AS item_name,
       kit_format, bundled IS NOT NULL AS included, bundled.listing_id AS bundled_listing_id,
       req.name AS required_speed_4k, caveats,
       COLLECT { MATCH (b)-[:ACCEPTS_CARD]->(f:CardFormat) RETURN f.name ORDER BY f.name } AS accepted_formats,
       CASE WHEN kit_item IS NOT NULL AND size(caveats) = 0 THEN 'OK'
            WHEN kit_item IS NOT NULL THEN 'WARN'
            WHEN bundled IS NOT NULL OR 'memory_card' IN $unresolved_kinds THEN 'UNKNOWN'
            ELSE 'MISSING' END AS status,
       CASE WHEN kit_item IS NOT NULL THEN 'kit_item'
            WHEN bundled IS NOT NULL THEN 'card_format_unknown'
            WHEN 'memory_card' IN $unresolved_kinds THEN 'unresolved_mention'
            ELSE 'none_in_kit' END AS reason,
       CASE WHEN kit_path IS NOT NULL THEN [{
              nodes: [n IN nodes(kit_path) | {name: n.name, label: labels(n)[-1]}],
              rels: [i IN range(0, size(relationships(kit_path)) - 1) |
                     {type: type(relationships(kit_path)[i]),
                      forward: startNode(relationships(kit_path)[i]) = nodes(kit_path)[i]}]
            }]
            ELSE [(b)-[r:ACCEPTS_CARD]->(x:CardFormat) |
                    {nodes: [{name: b.name, label: 'Body'}, {name: x.name, label: 'CardFormat'}],
                     rels: [{type: type(r), forward: true}]}]
       END
       + CASE WHEN speed_path IS NOT NULL THEN [{
              nodes: [n IN nodes(speed_path) | {name: n.name, label: labels(n)[-1]}],
              rels: [i IN range(0, size(relationships(speed_path)) - 1) |
                     {type: type(relationships(speed_path)[i]),
                      forward: startNode(relationships(speed_path)[i]) = nodes(speed_path)[i]}]
            }]
              WHEN kit_item IS NOT NULL AND req IS NOT NULL THEN
                   [(kit_item)-[r:RATED]->(x:SpeedClass) |
                      {nodes: [{name: kit_item.name, label: 'MemoryCard'}, {name: x.name, label: 'SpeedClass'}],
                       rels: [{type: type(r), forward: true}]}]
                 + [(b)-[r:NEEDS_FOR_4K]->(x:SpeedClass) |
                      {nodes: [{name: b.name, label: 'Body'}, {name: x.name, label: 'SpeedClass'}],
                       rels: [{type: type(r), forward: true}]}]
              ELSE [] END AS evidence
ORDER BY body_id
"""

CHEAPEST_FIXES = """// CHEAPEST_FIXES   ($needs: list<{body_id, requirement}>)
UNWIND $needs AS need
MATCH (b:Body {id: need.body_id})
CALL (b, need) {
  MATCH (b)-[:HAS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(x:Lens)
  WHERE need.requirement = 'lens'
    AND EXISTS { (x)-[:COVERS]->(:SensorFormat)-[:IMAGE_CIRCLE_COVERS]->(:SensorFormat)<-[:HAS_SENSOR]-(b) }
    AND NOT (x.focus_motor = 'screw_drive' AND coalesce(b.screw_drive_af, false) = false)
    AND NOT (x.focus_motor = 'af_p' AND coalesce(b.af_p, 'none') <> 'full')
  RETURN x AS option, 'buy_lens' AS action, null AS for_product_id
  UNION
  MATCH (b)-[:HAS_MOUNT]->(:Mount)<-[:FITS_BODY_MOUNT]-(a:Adapter)-[:ACCEPTS_LENS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(x:Lens)
  WHERE need.requirement = 'lens' AND a.id IN $product_ids
    AND EXISTS { (x)-[:COVERS]->(:SensorFormat)-[:IMAGE_CIRCLE_COVERS]->(:SensorFormat)<-[:HAS_SENSOR]-(b) }
    AND NOT (a.af_support = 'in_lens_motor_only' AND x.focus_motor = 'screw_drive')
  RETURN DISTINCT x AS option, 'buy_lens' AS action, null AS for_product_id
  UNION
  MATCH (b)-[:HAS_MOUNT]->(:Mount)<-[:FITS_BODY_MOUNT]-(x:Adapter)-[:ACCEPTS_LENS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(kl:Lens)
  WHERE need.requirement = 'lens' AND kl.id IN $product_ids
  RETURN x AS option, 'buy_adapter' AS action, kl.id AS for_product_id
  UNION
  MATCH (b)-[:USES_BATTERY]->(:BatteryStandard)<-[:IS_STANDARD]-(x:Battery)
  WHERE need.requirement = 'battery'
    AND (NOT EXISTS { (b)-[:SUPPORTS_BATTERY]->(:Battery) } OR EXISTS { (b)-[:SUPPORTS_BATTERY]->(x) })
  RETURN x AS option, 'buy_battery' AS action, null AS for_product_id
  UNION
  MATCH (b)-[:USES_BATTERY]->(:BatteryStandard)<-[:CHARGES]-(x:Charger)
  WHERE need.requirement = 'charging'
  RETURN x AS option, 'buy_charger' AS action, null AS for_product_id
  UNION
  MATCH (b)-[:ACCEPTS_CARD]->(f:CardFormat)<-[:IS_FORMAT]-(x:MemoryCard)
  WHERE need.requirement = 'memory_card'
    AND (f.id IN ['xqd', 'cfexpress-a', 'cfexpress-b']
         OR NOT EXISTS { (b)-[:NEEDS_FOR_4K]->(:SpeedClass) }
         OR EXISTS { (x)-[:RATED]->(:SpeedClass)-[:MEETS*0..3]->(:SpeedClass)<-[:NEEDS_FOR_4K]-(b) })
  RETURN x AS option, 'buy_memory_card' AS action, null AS for_product_id
}
WITH b, need, option, action, for_product_id
ORDER BY option.used_price_usd ASC,
         CASE WHEN EXISTS { (b)-[:SUPPORTS_BATTERY {level: 'limited'}]->(option) } THEN 1 ELSE 0 END,
         option.id ASC
WITH need, collect({product_id: option.id, name: option.name, kind: option.kind,
                    used_price_usd: option.used_price_usd, used_price_low_usd: option.used_price_low_usd,
                    used_price_high_usd: option.used_price_high_usd, price_basis: option.price_basis,
                    action: action, for_product_id: for_product_id})[0] AS fix
RETURN need.body_id AS body_id, need.requirement AS requirement, fix
ORDER BY body_id, requirement
"""

INCOMPATIBLE_ITEMS = """// INCOMPATIBLE_ITEMS
UNWIND $product_ids AS product_id
MATCH (p:Product {id: product_id})
WHERE p.kind <> 'body'
WITH p,
  CASE p.kind
    WHEN 'lens' THEN
         EXISTS { MATCH (p)-[:HAS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(b:Body)
                  WHERE b.id IN $body_ids AND NOT (p.focus_motor = 'af_p' AND coalesce(b.af_p, 'none') = 'none') }
      OR EXISTS { MATCH (p)-[:HAS_MOUNT]->(:Mount)<-[:ACCEPTS_LENS_MOUNT]-(:Adapter)-[:FITS_BODY_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(b:Body)
                  WHERE b.id IN $body_ids }
    WHEN 'adapter' THEN
         EXISTS { MATCH (p)-[:FITS_BODY_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(b:Body) WHERE b.id IN $body_ids }
    WHEN 'battery' THEN
         EXISTS { MATCH (p)-[:IS_STANDARD]->(:BatteryStandard)<-[:USES_BATTERY]-(b:Body)
                  WHERE b.id IN $body_ids AND (NOT EXISTS { (b)-[:SUPPORTS_BATTERY]->(:Battery) }
                                              OR EXISTS { (b)-[:SUPPORTS_BATTERY]->(p) }) }
    WHEN 'charger' THEN
         EXISTS { MATCH (p)-[:CHARGES]->(:BatteryStandard)<-[:USES_BATTERY]-(b:Body) WHERE b.id IN $body_ids }
    WHEN 'memory_card' THEN
         EXISTS { MATCH (p)-[:IS_FORMAT]->(:CardFormat)<-[:ACCEPTS_CARD]-(b:Body) WHERE b.id IN $body_ids }
    ELSE false
  END AS fits_a_kit_body
WHERE NOT fits_a_kit_body
RETURN p.id AS product_id, p.name AS name, p.kind AS kind,
       p.kind = 'lens' AND p.focus_motor = 'af_p' AND EXISTS {
         MATCH (p)-[:HAS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(b:Body) WHERE b.id IN $body_ids
       } AS af_p_unsupported,
       p.kind = 'battery' AND EXISTS {
         MATCH (p)-[:IS_STANDARD]->(:BatteryStandard)<-[:USES_BATTERY]-(b:Body)
         WHERE b.id IN $body_ids
       } AS battery_model_mismatch,
       [(p)-[r:HAS_MOUNT|FITS_BODY_MOUNT|IS_STANDARD|CHARGES|IS_FORMAT]->(x) |
          {nodes: [{name: p.name, label: labels(p)[-1]}, {name: x.name, label: labels(x)[-1]}],
           rels: [{type: type(r), forward: true}]}] AS evidence
ORDER BY product_id
"""

CANDIDATE_FIT = """// CANDIDATE_FIT   (what-if for an ambiguous mention)
UNWIND $candidate_ids AS candidate_id
MATCH (c:Product {id: candidate_id})
UNWIND $body_ids AS body_id
MATCH (b:Body {id: body_id})
RETURN c.id AS product_id, c.name AS name, b.id AS body_id, b.name AS body_name,
  CASE c.kind
    WHEN 'lens' THEN CASE
      WHEN EXISTS { (c)-[:HAS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(b) }
           AND NOT (c.focus_motor = 'af_p' AND coalesce(b.af_p, 'none') = 'none') THEN 'fits'
      WHEN EXISTS { MATCH (c)-[:HAS_MOUNT]->(:Mount)<-[:ACCEPTS_LENS_MOUNT]-(a:Adapter)-[:FITS_BODY_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(b)
                    WHERE a.id IN $product_ids } THEN 'fits_with_kit_adapter'
      WHEN EXISTS { (c)-[:HAS_MOUNT]->(:Mount)<-[:ACCEPTS_LENS_MOUNT]-(:Adapter)-[:FITS_BODY_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(b) }
           THEN 'needs_adapter'
      ELSE 'incompatible' END
    WHEN 'body' THEN 'is_a_body'
    WHEN 'adapter' THEN CASE WHEN EXISTS { (c)-[:FITS_BODY_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(b) } THEN 'fits' ELSE 'incompatible' END
    WHEN 'battery' THEN CASE
      WHEN EXISTS { (c)-[:IS_STANDARD]->(:BatteryStandard)<-[:USES_BATTERY]-(b) }
       AND (NOT EXISTS { (b)-[:SUPPORTS_BATTERY]->(:Battery) } OR EXISTS { (b)-[:SUPPORTS_BATTERY]->(c) })
        THEN 'fits' ELSE 'incompatible' END
    WHEN 'charger' THEN CASE WHEN EXISTS { (c)-[:CHARGES]->(:BatteryStandard)<-[:USES_BATTERY]-(b) } THEN 'fits' ELSE 'incompatible' END
    WHEN 'memory_card' THEN CASE WHEN EXISTS { (c)-[:IS_FORMAT]->(:CardFormat)<-[:ACCEPTS_CARD]-(b) } THEN 'fits' ELSE 'incompatible' END
  END AS outcome
ORDER BY product_id, body_id
"""

BODY_SUGGESTIONS = """// BODY_SUGGESTIONS   (no body in the kit)
MATCH (b:Body)
WITH b,
  COLLECT { MATCH (b)-[:HAS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(l:Lens)
            WHERE l.id IN $product_ids AND NOT (l.focus_motor = 'af_p' AND coalesce(b.af_p, 'none') = 'none')
            RETURN DISTINCT l.id ORDER BY l.id } AS direct_lens_ids,
  COLLECT { MATCH (b)-[:HAS_MOUNT]->(:Mount)<-[:FITS_BODY_MOUNT]-(:Adapter)-[:ACCEPTS_LENS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(l:Lens)
            WHERE l.id IN $product_ids RETURN DISTINCT l.id ORDER BY l.id } AS adaptable_lens_ids
WITH b, direct_lens_ids, [x IN adaptable_lens_ids WHERE NOT x IN direct_lens_ids] AS adapter_lens_ids
WITH b, direct_lens_ids, adapter_lens_ids, size(direct_lens_ids) + size(adapter_lens_ids) AS usable_lenses
WHERE usable_lenses > 0
RETURN b.id AS body_id, b.name AS body_name, b.used_price_usd AS used_price_usd,
       b.used_price_low_usd AS used_price_low_usd, b.used_price_high_usd AS used_price_high_usd,
       direct_lens_ids, adapter_lens_ids, usable_lenses
ORDER BY usable_lenses DESC, size(direct_lens_ids) DESC, used_price_usd ASC, body_id ASC
LIMIT 3
"""

KIT_COST = """// KIT_COST   ($listings: list<{listing_id, price_usd, product_ids, unresolved_count}>)
CALL () {
  UNWIND $fix_product_ids AS fix_id
  MATCH (p:Product {id: fix_id})
  RETURN sum(p.used_price_usd) AS fixes_total_usd, sum(p.used_price_low_usd) AS fixes_low_usd,
         sum(p.used_price_high_usd) AS fixes_high_usd
}
WITH fixes_total_usd, fixes_low_usd, fixes_high_usd,
  reduce(t = 0.0, l IN [x IN $listings WHERE x.price_usd IS NOT NULL] | t + l.price_usd) AS listed_total_usd,
  size([x IN $listings WHERE x.price_usd IS NULL]) AS unpriced_listings,
  reduce(t = 0.0, l IN [x IN $listings WHERE x.price_usd IS NOT NULL AND size(x.product_ids) > 0
                        AND x.unresolved_count = 0
                        AND all(pid IN x.product_ids WHERE pid IN $incompatible_ids)] | t + l.price_usd)
    AS avoidable_spend_usd
RETURN listed_total_usd, unpriced_listings, toFloat(fixes_total_usd) AS fixes_total_usd,
       toFloat(fixes_low_usd) AS fixes_low_usd, toFloat(fixes_high_usd) AS fixes_high_usd,
       listed_total_usd + toFloat(fixes_total_usd) AS estimated_total_usd,
       listed_total_usd + toFloat(fixes_low_usd) AS estimated_low_usd,
       listed_total_usd + toFloat(fixes_high_usd) AS estimated_high_usd, avoidable_spend_usd
"""

KIT_SUBGRAPH = """// KIT_SUBGRAPH   ($items: list<{id, role}>, role 'kit' or 'fix'; node keys are '<Label>:<id>')
UNWIND $items AS item
MATCH (p:Product {id: item.id})
OPTIONAL MATCH (p)-[r:HAS_MOUNT|HAS_SENSOR|COVERS|USES_BATTERY|IS_STANDARD|CHARGES|ACCEPTS_CARD|IS_FORMAT|FITS_BODY_MOUNT|ACCEPTS_LENS_MOUNT|NEEDS_FOR_4K|RATED]->(x)
WITH collect(DISTINCT {key: labels(p)[-1] + ':' + p.id, name: p.name, label: labels(p)[-1], role: item.role}) AS product_nodes,
     collect(DISTINCT CASE WHEN x IS NULL THEN null
                           ELSE {key: labels(x)[-1] + ':' + x.id, name: x.name, label: labels(x)[-1], role: 'reference'} END) AS reference_nodes,
     collect(DISTINCT CASE WHEN x IS NULL THEN null
                           ELSE {source: labels(p)[-1] + ':' + p.id, target: labels(x)[-1] + ':' + x.id, type: type(r)} END) AS product_edges,
     collect(DISTINCT x) AS reference_list, collect(DISTINCT p) AS product_list
CALL (product_list) {
  UNWIND product_list AS b
  MATCH (b:Body)-[r:SUPPORTS_BATTERY]->(x:Battery)
  WHERE x IN product_list
  RETURN collect(DISTINCT {source: 'Body:' + b.id, target: 'Battery:' + x.id, type: type(r)}) AS battery_edges
}
CALL (reference_list) {
  UNWIND reference_list AS a
  MATCH (a)-[r:IMAGE_CIRCLE_COVERS|MEETS]->(b)
  WHERE b IN reference_list AND a <> b
  RETURN collect(DISTINCT {source: labels(a)[-1] + ':' + a.id, target: labels(b)[-1] + ':' + b.id, type: type(r)}) AS reference_edges
}
RETURN product_nodes + reference_nodes AS nodes, product_edges + reference_edges + battery_edges AS edges
"""
