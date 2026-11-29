// PC parts graph (data/pc.rl). Serve it with: bash scripts/serve_bolt.sh 7687 pc
// 1. One motherboard and everything it connects to
MATCH (b:Motherboard {id: 'msi-mag-b550-tomahawk'})-[r]->(x) RETURN b, r, x;
// 2. Why a Ryzen 7 7800X3D won't go in a B550 board (pc-b's story): AM5 against AM4
MATCH p = (:Cpu {id: 'amd-ryzen-7-7800x3d'})-[:USES_SOCKET]->(:Socket) RETURN p UNION MATCH p = (:Motherboard {id: 'msi-mag-b550-tomahawk'})-[:USES_SOCKET]->(:Socket) RETURN p;
// 3. Processors that need a BIOS update on a B550 board
MATCH p = (:Cpu)-[:OF_GENERATION]->(:CpuGeneration)<-[s:SUPPORTS_GENERATION]-(:Chipset {id: 'b550'}) WHERE s.bios_update RETURN p;
// 4. Boards whose first BIOS already runs a newer generation (MSI's B450 MAX boards)
MATCH p = (:Motherboard)-[:BIOS_READY_FOR]->(:CpuGeneration) RETURN p;
// 5. Coolers that need a separate LGA1700 mounting kit
MATCH p = (:Cooler)-[f:FITS_SOCKET]->(:Socket {id: 'lga1700'}) WHERE f.mounting_kit RETURN p;
// 6. One name, two boards: the DDR4 and DDR5 versions of the PRO B760M-A WIFI
MATCH p = (:Alias {text: 'pro b760m-a wifi'})-[:ALIAS_OF]->(:Motherboard)-[:USES_MEMORY]->(:MemoryType) RETURN p;
// 7. A demo build: its listings and what they offer
MATCH p = (:Kit {id: 'pc-b'})-[:INCLUDES]->(:Listing)-[:OFFERS]->(:Product) RETURN p;
// 8. Every case and the board sizes it takes
MATCH p = (:Case)-[:FITS_BOARD]->(:FormFactor) RETURN p;
