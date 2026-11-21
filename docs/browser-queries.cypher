// 1. One camera and everything it connects to
MATCH (b:Body {id: 'canon-eos-r6'})-[r]->(x) RETURN b, r, x;
// 2. The adapter path that makes an EF lens fit an RF body (kit-b's story)
MATCH p = (:Body {id: 'canon-eos-r6'})-[:HAS_MOUNT]->(:Mount)<-[:FITS_BODY_MOUNT]-(:Adapter)-[:ACCEPTS_LENS_MOUNT]->(:Mount)<-[:HAS_MOUNT]-(:Lens {id: 'canon-ef-50-f18-stm'}) RETURN p;
// 3. Every adapter bridge between mounts
MATCH p = (:Mount)<-[:ACCEPTS_LENS_MOUNT]-(:Adapter)-[:FITS_BODY_MOUNT]->(:Mount) RETURN p;
// 4. Which cards are fast enough for the a7 III's 4K video
MATCH p = (:MemoryCard)-[:RATED]->(:SpeedClass)-[:MEETS*0..3]->(:SpeedClass)<-[:NEEDS_FOR_4K]-(:Body {id: 'sony-a7-iii'}) RETURN p;
// 5. One ambiguous name, two real lenses in two mounts
MATCH p = (:Alias {text: 'sigma 30mm f1.4 dc dn'})-[:ALIAS_OF]->(:Lens)-[:HAS_MOUNT]->(:Mount) RETURN p;
// 6. A demo kit: its listings and what they offer
MATCH p = (:Kit {id: 'kit-b'})-[:INCLUDES]->(:Listing)-[:OFFERS]->(:Product) RETURN p;
// 7. The whole catalog by mount
MATCH p = (:Product)-[:HAS_MOUNT]->(:Mount) RETURN p LIMIT 300;
