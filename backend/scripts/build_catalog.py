"""
Generates the comprehensive curated Felidae species catalog with all major recognized extant species across all 8 feline evolutionary lineages.
"""

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TAXON_IDS_PATH = REPO_ROOT / "backend/app/data/taxon_ids.json"


def _resolved_taxon_ids() -> dict:
    """Live-resolved iNaturalist/GBIF identifiers (backend/scripts/resolve_taxon_ids.py)."""
    payload = json.loads(TAXON_IDS_PATH.read_text(encoding="utf-8"))
    return payload["species"]


SPECIES = [
    # --- PANTHERA LINEAGE ---
    {
        "id": "panthera-leo",
        "common_name": "Lion",
        "scientific_name": "Panthera leo",
        "subfamily": "Pantherinae",
        "lineage": "Panthera",
        "genus": "Panthera",
        "conservation_status": "VU",
        "conservation_title": "Vulnerable (IUCN Red List)",
        "is_wild": True,
        "description": "The lion is a large felid native to Africa and India. Muscular and broad-chested with a tufted tail, adult males possess a magnificent dark mane. It is the only truly social wild cat, living in structured family prides.",
        "distinguishing_characteristics": [
            "Prominent mane in adult males",
            "Tawny yellow-gold unspotted coat in adults",
            "Black brush tuft at tail tip",
            "Social pride structure of related females and a coalition of males"
        ],
        "size_and_weight": "Head-body: 184-208 cm; Weight: 150-250 kg (males), 110-182 kg (females)",
        "geographic_range": "Sub-Saharan Africa; Gir National Park in Gujarat, Western India",
        "habitats": ["Savanna", "Grassland", "Open Woodland", "Scrubland"],
        "diet": "Apex obligate carnivore; primarily large ungulates (wildebeest, zebras, buffalo)",
        "behavior": "Social pride living; mostly nocturnal and crepuscular hunting; roaring audible up to 8 km.",
        "discovery_rarity": "Legendary",
        "xp_reward": 300,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a6/020_The_lion_king_Snyggve_in_the_Serengeti_National_Park_Photo_by_Giles_Laurent.jpg/1280px-020_The_lion_king_Snyggve_in_the_Serengeti_National_Park_Photo_by_Giles_Laurent.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a6/020_The_lion_king_Snyggve_in_the_Serengeti_National_Park_Photo_by_Giles_Laurent.jpg/960px-020_The_lion_king_Snyggve_in_the_Serengeti_National_Park_Photo_by_Giles_Laurent.jpg",
        "image_attribution": "Photo: Giles Laurent / Wikimedia Commons (CC BY-SA 4.0)",
        "inaturalist_taxon_id": 41965,
        "gbif_taxon_key": 5219404,
        "similar_species": [
            {
                "slug": "puma-concolor",
                "common_name": "Cougar / Mountain Lion",
                "differentiator": "Cougars have a smaller, sleeker head, no mane, white muzzle ring, and purr rather than roar."
            }
        ]
    },
    {
        "id": "panthera-tigris",
        "common_name": "Tiger",
        "scientific_name": "Panthera tigris",
        "subfamily": "Pantherinae",
        "lineage": "Panthera",
        "genus": "Panthera",
        "conservation_status": "EN",
        "conservation_title": "Endangered (IUCN Red List)",
        "is_wild": True,
        "description": "The tiger is the largest living cat species. Recognizable for its dark vertical stripes on reddish-orange fur with white underbellies. Solitary apex predators with an affinity for water and swimming.",
        "distinguishing_characteristics": [
            "Distinctive vertical black stripes unique to every individual",
            "Reddish-orange coat with white ventral coloration",
            "Prominent white spot ('ocellus') on the back of each ear",
            "Superior swimming and aquatic ambush capabilities"
        ],
        "size_and_weight": "Total length: up to 310 cm; Weight: 90-300 kg depending on subspecies",
        "geographic_range": "South Asia, Southeast Asia, and the Russian Far East",
        "habitats": ["Tropical Rainforest", "Mangrove Swamps", "Boreal Taiga", "Dry Deciduous Forest"],
        "diet": "Large ungulates including deer (sambar, chital), wild boar, and wild cattle",
        "behavior": "Solitary and territorial; patrol large home ranges; frequently bathes in rivers.",
        "discovery_rarity": "Legendary",
        "xp_reward": 350,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b0/Bengal_tiger_%28Panthera_tigris_tigris%29_female_3_crop.jpg/1280px-Bengal_tiger_%28Panthera_tigris_tigris%29_female_3_crop.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b0/Bengal_tiger_%28Panthera_tigris_tigris%29_female_3_crop.jpg/960px-Bengal_tiger_%28Panthera_tigris_tigris%29_female_3_crop.jpg",
        "image_attribution": "Photo: Charles J. Sharp / Wikimedia Commons (CC BY-SA 4.0)",
        "inaturalist_taxon_id": 41968,
        "gbif_taxon_key": 5219416,
        "similar_species": []
    },
    {
        "id": "panthera-onca",
        "common_name": "Jaguar",
        "scientific_name": "Panthera onca",
        "subfamily": "Pantherinae",
        "lineage": "Panthera",
        "genus": "Panthera",
        "conservation_status": "NT",
        "conservation_title": "Near Threatened (IUCN Red List)",
        "is_wild": True,
        "description": "The jaguar is the only extant Panthera species native to the Americas. Muscular and stocky, it possesses the most crushing bite force relative to body size of all cats, puncturing turtle carapaces with ease.",
        "distinguishing_characteristics": [
            "Large rosette patterns containing central black spots",
            "Exceptionally compact, muscular build with broad head and thick jaw",
            "Direct cranial bite strategy piercing temporal skull bones",
            "Strong affinity for swimming in rivers and swamps"
        ],
        "size_and_weight": "Head-body: 112-185 cm; Weight: 56-96 kg (exceptional males exceed 140 kg)",
        "geographic_range": "Southwestern US borderlands through Central America to the Pantanal and Amazon",
        "habitats": ["Tropical Rainforest", "Pantanal Wetlands", "Riverine Corridors"],
        "diet": "Broad generalist: caiman, capybaras, tapirs, turtles, and peccaries",
        "behavior": "Solitary apex predator; stalk-and-ambush hunter; adept swimmer.",
        "discovery_rarity": "Epic",
        "xp_reward": 275,
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/0/0a/Standing_jaguar.jpg",
        "thumbnail_url": "https://upload.wikimedia.org/wikipedia/commons/0/0a/Standing_jaguar.jpg",
        "image_attribution": "Photo: USFWS / Wikimedia Commons (Public domain)",
        "inaturalist_taxon_id": 41970,
        "gbif_taxon_key": 5219426,
        "similar_species": [
            {
                "slug": "panthera-pardus",
                "common_name": "Leopard",
                "differentiator": "Leopard rosettes lack interior black spots and leopards have longer, leaner frames."
            }
        ]
    },
    {
        "id": "panthera-pardus",
        "common_name": "Leopard",
        "scientific_name": "Panthera pardus",
        "subfamily": "Pantherinae",
        "lineage": "Panthera",
        "genus": "Panthera",
        "conservation_status": "VU",
        "conservation_title": "Vulnerable (IUCN Red List)",
        "is_wild": True,
        "description": "The leopard is famous for its supreme agility, stealth, and arboreal strength. It hoists carcasses heavier than its own body high into tree branches to protect them from hyenas and lions.",
        "distinguishing_characteristics": [
            "Dense rosettes with hollow, spot-free centers",
            "Slender athletic build with long balancing tail (60-100 cm)",
            "Master of climbing; rests and caches food aloft",
            "Frequent melanistic ('black panther') morphs in humid tropical zones"
        ],
        "size_and_weight": "Head-body: 90-196 cm; Weight: 37-90 kg (males), 28-60 kg (females)",
        "geographic_range": "Sub-Saharan Africa, Middle East, Central Asia, India, and China",
        "habitats": ["Savanna", "Woodland", "Temperate Forest", "Mountain Scrub"],
        "diet": "Opportunistic: antelopes, deer, baboons, and wild pigs",
        "behavior": "Nocturnal and solitary; caches prey in tree forks.",
        "discovery_rarity": "Epic",
        "xp_reward": 250,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/70/African_leopard_male_%28cropped%29.jpg/1280px-African_leopard_male_%28cropped%29.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/70/African_leopard_male_%28cropped%29.jpg/960px-African_leopard_male_%28cropped%29.jpg",
        "image_attribution": "Photo: Sumeet Moghe / Wikimedia Commons (CC BY-SA 4.0)",
        "inaturalist_taxon_id": 41966,
        "gbif_taxon_key": 5219436,
        "similar_species": [
            {
                "slug": "acinonyx-jubatus",
                "common_name": "Cheetah",
                "differentiator": "Cheetahs have solid round spots, facial tear marks, and tall slender builds."
            }
        ]
    },
    {
        "id": "panthera-uncia",
        "common_name": "Snow Leopard",
        "scientific_name": "Panthera uncia",
        "subfamily": "Pantherinae",
        "lineage": "Panthera",
        "genus": "Panthera",
        "conservation_status": "VU",
        "conservation_title": "Vulnerable (IUCN Red List)",
        "is_wild": True,
        "description": "The 'Ghost of the Mountains' roams the high peaks of Central Asia. Perfectly adapted to alpine conditions with thick smoky fur, broad snowshoe paws, and an enormous tail wrapped around its face for warmth.",
        "distinguishing_characteristics": [
            "Thick smoky-grey fur with muted black rosettes",
            "Exceptionally long, plush tail (80-105 cm) used as balance and muffler",
            "Fur-covered footpads providing snow traction",
            "Large nasal cavity warming frigid thin air before lung entry"
        ],
        "size_and_weight": "Head-body: 90-135 cm; Weight: 25-55 kg",
        "geographic_range": "High mountains of Central and South Asia (Himalayas, Tien Shan, Altai)",
        "habitats": ["Alpine Steppe", "Rocky Scree", "Glacial Moraines"],
        "diet": "Mountain ungulates (blue sheep/bharal, ibex, markhor) and marmots",
        "behavior": "Solitary cliff stalker; leaps up to 15 meters; non-roaring vocal anatomy.",
        "discovery_rarity": "Legendary",
        "xp_reward": 400,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a5/Irbis4.JPG/1280px-Irbis4.JPG",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a5/Irbis4.JPG/960px-Irbis4.JPG",
        "image_attribution": "Photo: Irbis1983 / Wikimedia Commons (Public domain)",
        "inaturalist_taxon_id": 41964,
        "gbif_taxon_key": 5219412,
        "similar_species": []
    },
    {
        "id": "neofelis-nebulosa",
        "common_name": "Clouded Leopard",
        "scientific_name": "Neofelis nebulosa",
        "subfamily": "Pantherinae",
        "lineage": "Panthera",
        "genus": "Neofelis",
        "conservation_status": "VU",
        "conservation_title": "Vulnerable (IUCN Red List)",
        "is_wild": True,
        "description": "A canopy specialist of Southeast Asian rainforests. It has the longest canines in proportion to skull size of any living carnivore and can climb down tree trunks headfirst like a squirrel.",
        "distinguishing_characteristics": [
            "Enormous canine teeth relative to head size (up to 4 cm)",
            "Large cloud-shaped irregular dark blotches",
            "Reversible ankle joints allowing head-first vertical descent",
            "Extremely long balancing tail and wide stabilizing paws"
        ],
        "size_and_weight": "Head-body: 68-108 cm; Weight: 11-23 kg",
        "geographic_range": "Southeast Asia, southern China, eastern Himalayas",
        "habitats": ["Primary Tropical Rainforest", "Montane Evergreen Forest"],
        "diet": "Primates (gibbons, macaques), deer, and wild pigs",
        "behavior": "Arboreal hunter; drops from branches onto terrestrial prey; nocturnal.",
        "discovery_rarity": "Legendary",
        "xp_reward": 360,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/39/Neofelis_nebulosa%2C_Clouded_leopard.jpg/1280px-Neofelis_nebulosa%2C_Clouded_leopard.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/39/Neofelis_nebulosa%2C_Clouded_leopard.jpg/960px-Neofelis_nebulosa%2C_Clouded_leopard.jpg",
        "image_attribution": "Photo: Rushenb / Wikimedia Commons (CC BY-SA 4.0)",
        "inaturalist_taxon_id": 41961,
        "gbif_taxon_key": 2435088,
        "similar_species": []
    },
    {
        "id": "neofelis-diardi",
        "common_name": "Sunda Clouded Leopard",
        "scientific_name": "Neofelis diardi",
        "subfamily": "Pantherinae",
        "lineage": "Panthera",
        "genus": "Neofelis",
        "conservation_status": "VU",
        "conservation_title": "Vulnerable (IUCN Red List)",
        "is_wild": True,
        "description": "Native to Borneo and Sumatra, genetically distinct from the mainland clouded leopard. It features smaller, darker cloud markings with distinctive central spots inside the clouds.",
        "distinguishing_characteristics": [
            "Darker overall pelage with smaller cloud blotches containing inner spots",
            "Proportionately huge canines and muscular arboreal limbs",
            "Heavy double dorsal stripe running along back",
            "Strictly restricted to the Sunda islands of Borneo and Sumatra"
        ],
        "size_and_weight": "Head-body: 70-105 cm; Weight: 12-26 kg",
        "geographic_range": "Islands of Borneo and Sumatra (Indonesia, Malaysia, Brunei)",
        "habitats": ["Lowland Dipterocarp Rainforest", "Peat Swamp Forest"],
        "diet": "Sambar deer, mouse deer, bearded pigs, proboscis monkeys",
        "behavior": "Canopy predator; highly elusive; threatened by palm oil deforestation.",
        "discovery_rarity": "Legendary",
        "xp_reward": 380,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b2/Borneo_clouded_leopard.jpg/1280px-Borneo_clouded_leopard.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b2/Borneo_clouded_leopard.jpg/960px-Borneo_clouded_leopard.jpg",
        "image_attribution": "Photo: www.photosbypaulo.com / Wikimedia Commons (CC BY-SA 3.0)",
        "inaturalist_taxon_id": 74744,
        "gbif_taxon_key": 5707172,
        "similar_species": [
            {
                "slug": "neofelis-nebulosa",
                "common_name": "Clouded Leopard",
                "differentiator": "Mainland clouded leopards are lighter yellow-tawny with larger, cleaner cloud markings."
            }
        ]
    },

    # --- BAY CAT LINEAGE ---
    {
        "id": "catopuma-temminckii",
        "common_name": "Asian Golden Cat",
        "scientific_name": "Catopuma temminckii",
        "subfamily": "Felinae",
        "lineage": "Bay Cat",
        "genus": "Catopuma",
        "conservation_status": "NT",
        "conservation_title": "Near Threatened (IUCN Red List)",
        "is_wild": True,
        "description": "A medium-sized forest cat of Southeast Asia exhibiting polymorphic coloration ranging from golden-red and dark brown to spotted and melanistic phases. Known for conspicuous white facial lines.",
        "distinguishing_characteristics": [
            "Conspicuous white lines flanked by dark brown stripes extending from inner eye corners upward",
            "Tail tip underside is conspicuously whitish and carried curled upward",
            "Solid golden, chestnut, or grey coat phase ('golden cat')",
            "Powerful stocky limbs adapted to mountain forests"
        ],
        "size_and_weight": "Head-body: 66-105 cm; Weight: 9-16 kg",
        "geographic_range": "Northeast India, Bhutan, Southeast Asia, southern China, Sumatra",
        "habitats": ["Subtropical & Tropical Montane Forest", "Dry Deciduous Forest"],
        "diet": "Muntjacs (barking deer), wild pigs, mouse deer, and ground birds",
        "behavior": "Both terrestrial and arboreal hunter; solitary; marks trails with urine and scent.",
        "discovery_rarity": "Epic",
        "xp_reward": 260,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d7/Asian_Golden_cat.jpg/1280px-Asian_Golden_cat.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d7/Asian_Golden_cat.jpg/960px-Asian_Golden_cat.jpg",
        "image_attribution": "Photo: Karen Stout / Wikimedia Commons (CC BY-SA 2.0)",
        "inaturalist_taxon_id": 42006,
        "gbif_taxon_key": 2435293,
        "similar_species": []
    },
    {
        "id": "catopuma-badia",
        "common_name": "Bay Cat / Bornean Cat",
        "scientific_name": "Catopuma badia",
        "subfamily": "Felinae",
        "lineage": "Bay Cat",
        "genus": "Catopuma",
        "conservation_status": "EN",
        "conservation_title": "Endangered (One of the world's most elusive cats)",
        "is_wild": True,
        "description": "Endemic exclusively to the island of Borneo. Characterized by its chestnut-red or slate-grey coat, long tapering tail with a pale underside, and rounded head with short ears.",
        "distinguishing_characteristics": [
            "Endemic strictly to Borneo island",
            "Long tail tapering toward tip with distinctive white ventral line",
            "Small rounded ears set low on the skull",
            "Extremely low camera-trap detection rates; fewer than 2,500 remain"
        ],
        "size_and_weight": "Head-body: 53-67 cm; Tail: 32-39 cm; Weight: 3-4 kg",
        "geographic_range": "Endemic to the island of Borneo (Indonesia & Malaysia)",
        "habitats": ["Dense Lowland Rainforest", "Highland Hill Forest"],
        "diet": "Small forest rodents, birds, and lizards",
        "behavior": "Extremely secretive forest specialist; primarily nocturnal; severely threatened by logging.",
        "discovery_rarity": "Legendary",
        "xp_reward": 450,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/ba/Bay_cat_1_Jim_Sanderson-cropped.jpg/1280px-Bay_cat_1_Jim_Sanderson-cropped.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/ba/Bay_cat_1_Jim_Sanderson-cropped.jpg/960px-Bay_cat_1_Jim_Sanderson-cropped.jpg",
        "image_attribution": "Photo: Jim Sanderson derivative work: Abujoy / Wikimedia Commons (CC BY-SA 3.0)",
        "inaturalist_taxon_id": 42005,
        "gbif_taxon_key": 2435294,
        "similar_species": []
    },
    {
        "id": "pardofelis-marmorata",
        "common_name": "Marbled Cat",
        "scientific_name": "Pardofelis marmorata",
        "subfamily": "Felinae",
        "lineage": "Bay Cat",
        "genus": "Pardofelis",
        "conservation_status": "NT",
        "conservation_title": "Near Threatened (IUCN Red List)",
        "is_wild": True,
        "description": "The marbled cat looks like a miniature clouded leopard, with marbled blotches and an extraordinarily long, bushy tail longer than its head-body length used to balance aloft in canopy vines.",
        "distinguishing_characteristics": [
            "Bushy tail exceeding the length of its head and body (up to 55 cm)",
            "Irregular clouded marbled patches with thick dark borders",
            "Flexible limbs with broad paws designed for canopy locomotion",
            "Miniature build weighing only 2-5 kg"
        ],
        "size_and_weight": "Head-body: 45-62 cm; Tail: 35-55 cm; Weight: 2-5 kg",
        "geographic_range": "Eastern Himalayas through Southeast Asia, Sumatra, and Borneo",
        "habitats": ["Tropical Moist Evergreen Forest", "Montane Rainforest"],
        "diet": "Arboreal rodents, squirrels, tree birds, and bats",
        "behavior": "Almost exclusively arboreal and crepuscular; acrobatic forest canopy dweller.",
        "discovery_rarity": "Epic",
        "xp_reward": 270,
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/3/3f/Marbled_cat_borneo.jpg",
        "thumbnail_url": "https://upload.wikimedia.org/wikipedia/commons/3/3f/Marbled_cat_borneo.jpg",
        "image_attribution": "Photo: Johan Embréus (Embreus ) / Wikimedia Commons (CC BY 3.0)",
        "inaturalist_taxon_id": 41963,
        "gbif_taxon_key": 2435091,
        "similar_species": [
            {
                "slug": "neofelis-nebulosa",
                "common_name": "Clouded Leopard",
                "differentiator": "Clouded leopards are four times heavier with massive canines and shorter relative tails."
            }
        ]
    },

    # --- CARACAL LINEAGE ---
    {
        "id": "caracal-caracal",
        "common_name": "Caracal",
        "scientific_name": "Caracal caracal",
        "subfamily": "Felinae",
        "lineage": "Caracal",
        "genus": "Caracal",
        "conservation_status": "LC",
        "conservation_title": "Least Concern (IUCN Red List)",
        "is_wild": True,
        "description": "Characterized by long black ear tufts and an unspotted tawny-red coat. Known for its acrobatic vertical jumps snatching birds out of mid-air up to 3 meters above the ground.",
        "distinguishing_characteristics": [
            "Extremely long black ear tufts exceeding 4.5 cm",
            "Uniform reddish-tawny coat without torso spotting",
            "20 individual ear muscles directing auditory radar",
            "Astounding aerial leaping ability catching flying gamebirds"
        ],
        "size_and_weight": "Head-body: 65-108 cm; Weight: 8-18 kg",
        "geographic_range": "Africa, Middle East, Central Asia, and northwestern India",
        "habitats": ["Semi-desert", "Savanna", "Scrubland", "Dry Woodland"],
        "diet": "Guineafowl, francolins, hares, rodents, and small antelopes",
        "behavior": "Nocturnal and solitary; marks territory with scent and claw markings.",
        "discovery_rarity": "Epic",
        "xp_reward": 240,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/75/Caracal_on_the_road%2C_early_morning_in_Kgalagadi_%2836173878220%29_%28cropped%29.jpg/1280px-Caracal_on_the_road%2C_early_morning_in_Kgalagadi_%2836173878220%29_%28cropped%29.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/75/Caracal_on_the_road%2C_early_morning_in_Kgalagadi_%2836173878220%29_%28cropped%29.jpg/960px-Caracal_on_the_road%2C_early_morning_in_Kgalagadi_%2836173878220%29_%28cropped%29.jpg",
        "image_attribution": "Photo: Derek Keats / Wikimedia Commons (CC BY 2.0)",
        "inaturalist_taxon_id": 42009,
        "gbif_taxon_key": 2435284,
        "similar_species": [
            {
                "slug": "leptailurus-serval",
                "common_name": "Serval",
                "differentiator": "Servals are heavily spotted with round dish-like ears; caracals are unspotted with tufted ears."
            }
        ]
    },
    {
        "id": "caracal-aurata",
        "common_name": "African Golden Cat",
        "scientific_name": "Caracal aurata",
        "subfamily": "Felinae",
        "lineage": "Caracal",
        "genus": "Caracal",
        "conservation_status": "VU",
        "conservation_title": "Vulnerable (IUCN Red List)",
        "is_wild": True,
        "description": "Endemic to the equatorial rainforests of Central and West Africa. Exhibiting rich golden-red to slate-grey coloration, it is twice the size of a domestic cat and closely related to the caracal.",
        "distinguishing_characteristics": [
            "Rounded head with small ears lacking long caracal-style tufts",
            "Coat varies from bright reddish-gold to silver-grey or chocolate",
            "Variable spotting, often prominent on belly and inner legs",
            "Specialized inhabitant of the Congo Basin tropical forests"
        ],
        "size_and_weight": "Head-body: 61-101 cm; Weight: 5.5-16 kg",
        "geographic_range": "Equatorial rainforest belt of Central and West Africa (Congo Basin)",
        "habitats": ["Dense Lowland Evergreen Rainforest", "Cloud Forest"],
        "diet": "Forest duikers, giant pouched rats, monkeys, and tree pangolins",
        "behavior": "Secretive terrestrial stalker; rarely observed directly; threatened by bushmeat hunting.",
        "discovery_rarity": "Legendary",
        "xp_reward": 340,
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/2/29/Caracal_aurata_Tanzania_%28cropped%29.png",
        "thumbnail_url": "https://upload.wikimedia.org/wikipedia/commons/2/29/Caracal_aurata_Tanzania_%28cropped%29.png",
        "image_attribution": "Photo: Greco & Rovero / Wikimedia Commons (CC BY 4.0)",
        "inaturalist_taxon_id": 74742,
        "gbif_taxon_key": 2435285,
        "similar_species": []
    },
    {
        "id": "leptailurus-serval",
        "common_name": "Serval",
        "scientific_name": "Leptailurus serval",
        "subfamily": "Felinae",
        "lineage": "Caracal",
        "genus": "Leptailurus",
        "conservation_status": "LC",
        "conservation_title": "Least Concern (IUCN Red List)",
        "is_wild": True,
        "description": "Has the longest legs and biggest ears relative to body size of any cat. These acoustic radar adaptations allow it to pinpoint burrowing rodents beneath savanna reeds and pounce in high parabolic arcs.",
        "distinguishing_characteristics": [
            "Disproportionately long, slender stilting legs",
            "Enormous upright oval ears set closely together",
            "Golden coat with bold black spots merging into neck bars",
            "High arching vertical pounce with >50% hunting success"
        ],
        "size_and_weight": "Head-body: 59-100 cm; Shoulder height: 54-62 cm; Weight: 7-18 kg",
        "geographic_range": "Sub-Saharan Africa, centered on well-watered savanna wetlands",
        "habitats": ["Reed Beds", "Wet Savanna", "Riparian Marshes"],
        "diet": "Small rodents (vlei rats), birds, frogs, and lizards",
        "behavior": "Auditory hunter; stalks through tall grass; solitary.",
        "discovery_rarity": "Epic",
        "xp_reward": 230,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/94/Serval_%28Leptailurus_serval%29%2C_parque_nacional_de_Tarangire%2C_Tanzania%2C_2024-05-25%2C_DD_54.jpg/1280px-Serval_%28Leptailurus_serval%29%2C_parque_nacional_de_Tarangire%2C_Tanzania%2C_2024-05-25%2C_DD_54.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/94/Serval_%28Leptailurus_serval%29%2C_parque_nacional_de_Tarangire%2C_Tanzania%2C_2024-05-25%2C_DD_54.jpg/960px-Serval_%28Leptailurus_serval%29%2C_parque_nacional_de_Tarangire%2C_Tanzania%2C_2024-05-25%2C_DD_54.jpg",
        "image_attribution": "Photo: Diego Delso / Wikimedia Commons (CC BY-SA 4.0)",
        "inaturalist_taxon_id": 42004,
        "gbif_taxon_key": 2435288,
        "similar_species": [
            {
                "slug": "caracal-caracal",
                "common_name": "Caracal",
                "differentiator": "Caracals have pointed tufted ears and uniform unspotted red coats."
            }
        ]
    },

    # --- OCELOT LINEAGE (Neotropical Small Cats) ---
    {
        "id": "leopardus-pardalis",
        "common_name": "Ocelot",
        "scientific_name": "Leopardus pardalis",
        "subfamily": "Felinae",
        "lineage": "Ocelot",
        "genus": "Leopardus",
        "conservation_status": "LC",
        "conservation_title": "Least Concern (IUCN Red List)",
        "is_wild": True,
        "description": "Medium-sized neotropical spotted cat ranging from southern Texas to northern Argentina. Marked with longitudinal chains of elongated rosettes and parallel cheek stripes.",
        "distinguishing_characteristics": [
            "Chains of dark-bordered elongated spots running in lines down the body",
            "Prominent white spot ('ocellus') on back of each ear",
            "Muscular body weighing 8-16 kg",
            "Reversible ankle joints for tree climbing"
        ],
        "size_and_weight": "Head-body: 68-100 cm; Weight: 8-16 kg",
        "geographic_range": "Southern Texas through Central America to Northern Argentina",
        "habitats": ["Tropical Rainforest", "Thorn Scrub", "Mangroves"],
        "diet": "Opossums, armadillos, rodents, birds, and iguanas",
        "behavior": "Nocturnal and solitary; maintains scent-sprayed pathways.",
        "discovery_rarity": "Rare",
        "xp_reward": 160,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/91/016_Ocelot_in_Encontro_das_%C3%81guas_State_Park_Photo_by_Giles_Laurent.jpg/1280px-016_Ocelot_in_Encontro_das_%C3%81guas_State_Park_Photo_by_Giles_Laurent.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/91/016_Ocelot_in_Encontro_das_%C3%81guas_State_Park_Photo_by_Giles_Laurent.jpg/960px-016_Ocelot_in_Encontro_das_%C3%81guas_State_Park_Photo_by_Giles_Laurent.jpg",
        "image_attribution": "Photo: Giles Laurent / Wikimedia Commons (CC BY-SA 4.0)",
        "inaturalist_taxon_id": 41989,
        "gbif_taxon_key": 2435165,
        "similar_species": [
            {
                "slug": "leopardus-wiedii",
                "common_name": "Margay",
                "differentiator": "Margays are half the size with proportionally giant eyes and longer tails."
            }
        ]
    },
    {
        "id": "leopardus-wiedii",
        "common_name": "Margay",
        "scientific_name": "Leopardus wiedii",
        "subfamily": "Felinae",
        "lineage": "Ocelot",
        "genus": "Leopardus",
        "conservation_status": "NT",
        "conservation_title": "Near Threatened (IUCN Red List)",
        "is_wild": True,
        "description": "The supreme acrobat of the cat family. Its hind ankles can rotate 180 degrees, allowing it to run vertically down tree trunks headfirst and hang from branches by a single foot.",
        "distinguishing_characteristics": [
            "Enormous nocturnal eyes adapted for rainforest canopy depth perception",
            "Hind ankles rotate 180° inward for acrobatic tree navigation",
            "Extremely long tail (70% of head-body length) for balance",
            "Vocal mimicry of prey species (e.g. pied tamarin infants)"
        ],
        "size_and_weight": "Head-body: 48-79 cm; Tail: 33-51 cm; Weight: 2.6-4 kg",
        "geographic_range": "Mexico through Central America to northern Argentina and Uruguay",
        "habitats": ["Dense Tropical Rainforest", "Montane Cloud Forest"],
        "diet": "Canopy rodents, squirrels, tree frogs, fruit, and small birds",
        "behavior": "Strictly arboreal and nocturnal; lives life in high canopy branches.",
        "discovery_rarity": "Rare",
        "xp_reward": 200,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/bd/Margay_in_Costa_Rica.jpg/1280px-Margay_in_Costa_Rica.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/b/bd/Margay_in_Costa_Rica.jpg/960px-Margay_in_Costa_Rica.jpg",
        "image_attribution": "Photo: Supreet Sahoo / Wikimedia Commons (CC BY-SA 4.0)",
        "inaturalist_taxon_id": 41990,
        "gbif_taxon_key": 2435166,
        "similar_species": [
            {
                "slug": "leopardus-pardalis",
                "common_name": "Ocelot",
                "differentiator": "Ocelots are much heavier with smaller relative eye diameters."
            }
        ]
    },
    {
        "id": "leopardus-jacobita",
        "common_name": "Andean Mountain Cat",
        "scientific_name": "Leopardus jacobita",
        "subfamily": "Felinae",
        "lineage": "Ocelot",
        "genus": "Leopardus",
        "conservation_status": "EN",
        "conservation_title": "Endangered (Fewer than 2,500 mature individuals)",
        "is_wild": True,
        "description": "One of the rarest, most endangered felids in existence. Surviving only on barren, freezing Andean slopes above 3,500 meters, it preys almost exclusively on mountain viscachas.",
        "distinguishing_characteristics": [
            "Thick cylindrical tail with 6-9 dark brown rings, almost as long as body",
            "Ash-grey plush coat with orange-brown vertical flank bars",
            "Strictly restricted to high rocky scree in the Andes (>3,500 m)",
            "Specialized predator of chinchillas and mountain viscachas"
        ],
        "size_and_weight": "Head-body: 57-64 cm; Tail: 41-48 cm; Weight: 4-5 kg",
        "geographic_range": "High Andes of Peru, Bolivia, northern Chile, and northwest Argentina",
        "habitats": ["High Andean Puna", "Rocky Scree", "Cold Arid Steppe"],
        "diet": "Mountain viscachas (Lagidium viscacia) and high-elevation rodents",
        "behavior": "Solitary scree climber; counterbalances rapid leaps with thick tail.",
        "discovery_rarity": "Legendary",
        "xp_reward": 450,
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/e/e0/Andean_cat_1_Jim_Sanderson.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e0/Andean_cat_1_Jim_Sanderson.jpg/960px-Andean_cat_1_Jim_Sanderson.jpg",
        "image_attribution": "Photo: Jim Sanderson / Wikimedia Commons (CC BY-SA 3.0)",
        "inaturalist_taxon_id": 41987,
        "gbif_taxon_key": 2435171,
        "similar_species": []
    },
    {
        "id": "leopardus-guigna",
        "common_name": "Kodkod / Guiña",
        "scientific_name": "Leopardus guigna",
        "subfamily": "Felinae",
        "lineage": "Ocelot",
        "genus": "Leopardus",
        "conservation_status": "VU",
        "conservation_title": "Vulnerable (Smallest cat in the Americas)",
        "is_wild": True,
        "description": "The smallest wild cat in the Americas, weighing only 1.5-3 kg. Native to the temperate Valdivian rainforests of Chile and adjacent Argentina, it has a tiny face, bushy ringed tail, and black spots.",
        "distinguishing_characteristics": [
            "Smallest felid in the Western Hemisphere (1.5-3 kg)",
            "Brownish-yellow coat densely covered in small round black spots",
            "Bushy tail with 10-12 dark rings",
            "High rate of melanism (pure black morphs common)"
        ],
        "size_and_weight": "Head-body: 37-51 cm; Weight: 1.5-3 kg",
        "geographic_range": "Central and southern Chile, western border of Argentina",
        "habitats": ["Valdivian Temperate Rainforest", "Southern Beech Forests"],
        "diet": "Small forest rodents, thrushes, chucao tapaculos, lizards",
        "behavior": "Agile climber; nests in tree hollows; threatened by forest fragmentation.",
        "discovery_rarity": "Rare",
        "xp_reward": 210,
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/d/d0/Leopardus_guigna.jpeg",
        "thumbnail_url": "https://upload.wikimedia.org/wikipedia/commons/d/d0/Leopardus_guigna.jpeg",
        "image_attribution": "Photo: Mauro Tammone / Wikimedia Commons (CC BY 3.0)",
        "inaturalist_taxon_id": 41986,
        "gbif_taxon_key": 2435170,
        "similar_species": []
    },
    {
        "id": "leopardus-geoffroyi",
        "common_name": "Geoffroy's Cat",
        "scientific_name": "Leopardus geoffroyi",
        "subfamily": "Felinae",
        "lineage": "Ocelot",
        "genus": "Leopardus",
        "conservation_status": "LC",
        "conservation_title": "Least Concern (IUCN Red List)",
        "is_wild": True,
        "description": "Native to the southern half of South America. About the size of a domestic cat, covered in countless small black spots, and renowned for frequently standing upright on its hind legs to survey surroundings.",
        "distinguishing_characteristics": [
            "Regularly stands upright on hind legs ('tripod stance') to peer over tall grass",
            "Numerous small, clearly separated black spots over silvery-ochre coat",
            "Excellent swimmer that readily enters wetlands for fish and frogs",
            "Dark cheek lines and prominent white ear patches"
        ],
        "size_and_weight": "Head-body: 45-75 cm; Weight: 2-6 kg",
        "geographic_range": "Pampas and Gran Chaco of Argentina, Bolivia, Brazil, Paraguay, Uruguay",
        "habitats": ["Pampas Grassland", "Chaco Scrub", "Savanna", "Wetlands"],
        "diet": "Hares, rodents, marsh birds, fish, and frogs",
        "behavior": "Solitary and nocturnal; uses tree crotches as latrines and resting sites.",
        "discovery_rarity": "Uncommon",
        "xp_reward": 140,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d9/Salzkatze.jpg/1280px-Salzkatze.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d9/Salzkatze.jpg/960px-Salzkatze.jpg",
        "image_attribution": "Photo: Daf-de / Wikimedia Commons (CC BY 2.5)",
        "inaturalist_taxon_id": 41985,
        "gbif_taxon_key": 2435169,
        "similar_species": []
    },

    # --- LYNX LINEAGE ---
    {
        "id": "lynx-lynx",
        "common_name": "Eurasian Lynx",
        "scientific_name": "Lynx lynx",
        "subfamily": "Felinae",
        "lineage": "Lynx",
        "genus": "Lynx",
        "conservation_status": "LC",
        "conservation_title": "Least Concern (IUCN Red List)",
        "is_wild": True,
        "description": "The largest of the four lynx species and third largest European predator. Characterized by long black ear tufts, flared facial ruff, powerful hindquarters, and huge snowshoe paws.",
        "distinguishing_characteristics": [
            "Prominent 4 cm black ear tufts acting as acoustic aids",
            "Short bobbed tail ending in a completely black tip",
            "Wide facial ruff framing the jaw",
            "Furred, webbed paws distributing weight across deep winter snow"
        ],
        "size_and_weight": "Head-body: 80-130 cm; Weight: 18-30 kg (males), 14-21 kg (females)",
        "geographic_range": "Northern and Eastern Europe, Siberia, and Central Asia",
        "habitats": ["Boreal Taiga", "Temperate Broadleaf Forest", "Montane Woodlands"],
        "diet": "Medium-sized ungulates (roe deer, chamois) and mountain hares",
        "behavior": "Solitary stalker; exceptional sight and hearing; patrols vast home ranges.",
        "discovery_rarity": "Epic",
        "xp_reward": 220,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/49/Lynx_Nationalpark_Bayerischer_Wald_01.jpg/1280px-Lynx_Nationalpark_Bayerischer_Wald_01.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/49/Lynx_Nationalpark_Bayerischer_Wald_01.jpg/960px-Lynx_Nationalpark_Bayerischer_Wald_01.jpg",
        "image_attribution": "Photo: Aconcagua / Wikimedia Commons (CC BY-SA 3.0)",
        "inaturalist_taxon_id": 41976,
        "gbif_taxon_key": 2435272,
        "similar_species": [
            {
                "slug": "lynx-canadensis",
                "common_name": "Canada Lynx",
                "differentiator": "Canada lynx are smaller (8-14 kg) with silver coats and even bigger snowshoe paws."
            }
        ]
    },
    {
        "id": "lynx-rufus",
        "common_name": "Bobcat",
        "scientific_name": "Lynx rufus",
        "subfamily": "Felinae",
        "lineage": "Lynx",
        "genus": "Lynx",
        "conservation_status": "LC",
        "conservation_title": "Least Concern (IUCN Red List)",
        "is_wild": True,
        "description": "Adaptable North American predator ranging from southern Canada to central Mexico. Named for its stubby bobbed tail, which uniquely features a bright white underside at the tip.",
        "distinguishing_characteristics": [
            "Tail tip is black on dorsal side but clear bright white underneath",
            "Reddish-brown to grey-brown pelage with dark bar markings on forelimbs",
            "Moderate black ear tufts shorter than Canadian lynx",
            "White eye circles and white ear spots"
        ],
        "size_and_weight": "Head-body: 65-105 cm; Weight: 6-15 kg",
        "geographic_range": "North America from southern Canada throughout the US to central Mexico",
        "habitats": ["Chaparral", "Forests", "Semi-desert", "Swamps"],
        "diet": "Cottontail rabbits, hares, rodents, birds, and young ungulates",
        "behavior": "Crepuscular and territorial; agile climber and swimmer.",
        "discovery_rarity": "Uncommon",
        "xp_reward": 110,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4e/Bobcat_at_Columbus_Zoo_Boo.jpg/1280px-Bobcat_at_Columbus_Zoo_Boo.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4e/Bobcat_at_Columbus_Zoo_Boo.jpg/960px-Bobcat_at_Columbus_Zoo_Boo.jpg",
        "image_attribution": "Photo: Becker1999 (Paul and Cathy) / Wikimedia Commons (CC BY 2.0)",
        "inaturalist_taxon_id": 41979,
        "gbif_taxon_key": 2435261,
        "similar_species": [
            {
                "slug": "lynx-canadensis",
                "common_name": "Canada Lynx",
                "differentiator": "Canada lynx tails are solid black all around the tip with no white underside."
            }
        ]
    },
    {
        "id": "lynx-canadensis",
        "common_name": "Canada Lynx",
        "scientific_name": "Lynx canadensis",
        "subfamily": "Felinae",
        "lineage": "Lynx",
        "genus": "Lynx",
        "conservation_status": "LC",
        "conservation_title": "Least Concern (IUCN Red List)",
        "is_wild": True,
        "description": "Specialized boreal hunter whose population numbers fluctuate in tandem with the 10-year abundance cycle of snowshoe hares. Has enormous snowshoe paws with low foot loading.",
        "distinguishing_characteristics": [
            "Tail tip is entirely black on all sides",
            "Huge fur-padded paws creating low pressure on powder snow",
            "Very long ear tufts (>3.5 cm) and flared beard ruff",
            "Silvery-grey thick winter fur with faint markings"
        ],
        "size_and_weight": "Head-body: 75-100 cm; Weight: 8-16 kg",
        "geographic_range": "Boreal forests of Canada and Alaska, northern tier of US states",
        "habitats": ["Boreal Taiga", "Subalpine Conifer Forest"],
        "diet": "Snowshoe hares (75-97% of diet), grouse, and red squirrels",
        "behavior": "Crepuscular and nocturnal; travels silently through deep snow.",
        "discovery_rarity": "Rare",
        "xp_reward": 190,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/1a/Canada_lynx_by_Michael_Zahra_%28cropped%29.jpg/1280px-Canada_lynx_by_Michael_Zahra_%28cropped%29.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/1a/Canada_lynx_by_Michael_Zahra_%28cropped%29.jpg/960px-Canada_lynx_by_Michael_Zahra_%28cropped%29.jpg",
        "image_attribution": "Photo: Michael Zahra / Wikimedia Commons (CC BY-SA 3.0)",
        "inaturalist_taxon_id": 41977,
        "gbif_taxon_key": 2435270,
        "similar_species": []
    },
    {
        "id": "lynx-pardinus",
        "common_name": "Iberian Lynx",
        "scientific_name": "Lynx pardinus",
        "subfamily": "Felinae",
        "lineage": "Lynx",
        "genus": "Lynx",
        "conservation_status": "VU",
        "conservation_title": "Vulnerable (Conservation Triumph from <100 individuals)",
        "is_wild": True,
        "description": "The world's most threatened felid in 2002, now recovering in Spain and Portugal thanks to historic reintroduction initiatives. Features heavy leopard-like spots and a rabbit-dependent diet.",
        "distinguishing_characteristics": [
            "Intensely spotted coat with crisp, dark, leopard-like markings",
            "Long pointed ear tufts and pronounced dual-pointed facial beard",
            "Strict dietary dependence on European wild rabbits (>80%)",
            "Endemic to Mediterranean maquis scrub of Spain and Portugal"
        ],
        "size_and_weight": "Head-body: 68-82 cm; Weight: 9-15 kg",
        "geographic_range": "Iberian Peninsula (Andalusia, Castilla-La Mancha, Extremadura, Alentejo)",
        "habitats": ["Mediterranean Scrubland (Maquis)", "Holm Oak Dehesa"],
        "diet": "European wild rabbits (Oryctolagus cunicuniculus)",
        "behavior": "Solitary territorial predator; European rewilding flagship.",
        "discovery_rarity": "Legendary",
        "xp_reward": 380,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/3b/Lince_ib%C3%A9rico_%28Lynx_pardinus%29%2C_Almuradiel%2C_Ciudad_Real%2C_Espa%C3%B1a%2C_2021-12-19%2C_DD_07.jpg/1280px-Lince_ib%C3%A9rico_%28Lynx_pardinus%29%2C_Almuradiel%2C_Ciudad_Real%2C_Espa%C3%B1a%2C_2021-12-19%2C_DD_07.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/3b/Lince_ib%C3%A9rico_%28Lynx_pardinus%29%2C_Almuradiel%2C_Ciudad_Real%2C_Espa%C3%B1a%2C_2021-12-19%2C_DD_07.jpg/960px-Lince_ib%C3%A9rico_%28Lynx_pardinus%29%2C_Almuradiel%2C_Ciudad_Real%2C_Espa%C3%B1a%2C_2021-12-19%2C_DD_07.jpg",
        "image_attribution": "Photo: Diego Delso / Wikimedia Commons (CC BY-SA 4.0)",
        "inaturalist_taxon_id": 41978,
        "gbif_taxon_key": 2435266,
        "similar_species": []
    },

    # --- PUMA LINEAGE ---
    {
        "id": "acinonyx-jubatus",
        "common_name": "Cheetah",
        "scientific_name": "Acinonyx jubatus",
        "subfamily": "Felinae",
        "lineage": "Puma",
        "genus": "Acinonyx",
        "conservation_status": "VU",
        "conservation_title": "Vulnerable (IUCN Red List)",
        "is_wild": True,
        "description": "The fastest terrestrial mammal, capable of bursts up to 112 km/h (70 mph). Evolutionarily specialized with semi-retractile claws for traction, deep chest, and dark facial tear lines.",
        "distinguishing_characteristics": [
            "Black tear stripes from eye corners to mouth to reduce solar glare",
            "Solid small round black spots over golden fur",
            "Semi-retractile claws functioning like track sprint spikes",
            "Deep chest and flexible spine enabling massive sprinting strides"
        ],
        "size_and_weight": "Head-body: 110-150 cm; Weight: 21-72 kg",
        "geographic_range": "Eastern and Southern Africa; relict Asiatic cheetah population in Iran",
        "habitats": ["Savanna", "Open Grassland", "Arid Scrub", "Semi-desert"],
        "diet": "Medium ungulates (Thomson's gazelle, impala, springbok) and hares",
        "behavior": "Diurnal hunter avoiding larger nocturnal carnivores; high-speed sprint chase.",
        "discovery_rarity": "Epic",
        "xp_reward": 250,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/92/Male_cheetah_facing_left_in_South_Africa.jpg/1280px-Male_cheetah_facing_left_in_South_Africa.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/92/Male_cheetah_facing_left_in_South_Africa.jpg/960px-Male_cheetah_facing_left_in_South_Africa.jpg",
        "image_attribution": "Photo: AfricanConservation / Wikimedia Commons (CC BY-SA 4.0)",
        "inaturalist_taxon_id": 41951,
        "gbif_taxon_key": 2435133,
        "similar_species": [
            {
                "slug": "panthera-pardus",
                "common_name": "Leopard",
                "differentiator": "Leopards are stocky with rosettes; cheetahs have solid dots and tear stripes."
            }
        ]
    },
    {
        "id": "puma-concolor",
        "common_name": "Cougar / Mountain Lion",
        "scientific_name": "Puma concolor",
        "subfamily": "Felinae",
        "lineage": "Puma",
        "genus": "Puma",
        "conservation_status": "LC",
        "conservation_title": "Least Concern (IUCN Red List)",
        "is_wild": True,
        "description": "Holds the record for the broadest latitudinal range of any native terrestrial mammal in the Western Hemisphere, stretching from northern Yukon to Patagonia. A large, solitary purring cat.",
        "distinguishing_characteristics": [
            "Tawny-beige unspotted coat with white muzzle ring and black whisker spots",
            "Cylindrical tail with prominent dark black tip",
            "Massive hind legs powering vertical leaps of up to 5.5 meters",
            "Purring felid; lacks hyoid elasticity required to roar"
        ],
        "size_and_weight": "Head-body: 100-155 cm; Weight: 53-100 kg (males), 29-64 kg (females)",
        "geographic_range": "Western Canada and US through Central and South America to Tierra del Fuego",
        "habitats": ["Montane Forests", "Chaparral", "Canyonlands", "Grasslands"],
        "diet": "Deer (mule deer, white-tailed deer), elk, bighorn sheep, and smaller mammals",
        "behavior": "Solitary ambush hunter; caches kills under brush and snow.",
        "discovery_rarity": "Rare",
        "xp_reward": 180,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d6/Mountain_Lion_in_Glacier_National_Park.jpg/1280px-Mountain_Lion_in_Glacier_National_Park.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d6/Mountain_Lion_in_Glacier_National_Park.jpg/960px-Mountain_Lion_in_Glacier_National_Park.jpg",
        "image_attribution": "Photo: National Park Service / Wikimedia Commons (Public domain)",
        "inaturalist_taxon_id": 42007,
        "gbif_taxon_key": 2435099,
        "similar_species": [
            {
                "slug": "panthera-leo",
                "common_name": "Lion",
                "differentiator": "Lions have much larger skulls, male manes, pride lifestyle, and roar."
            }
        ]
    },
    {
        "id": "herpailurus-yagouaroundi",
        "common_name": "Jaguarundi",
        "scientific_name": "Herpailurus yagouaroundi",
        "subfamily": "Felinae",
        "lineage": "Puma",
        "genus": "Herpailurus",
        "conservation_status": "LC",
        "conservation_title": "Least Concern (IUCN Red List)",
        "is_wild": True,
        "description": "An unusual neotropical cat with an otter-like body, short limbs, small flattened head, and unspotted coat occurring in grey and red color morphs. Predominantly active by day.",
        "distinguishing_characteristics": [
            "Otter-like low elongated silhouette with short legs and long tail",
            "Unspotted coat in two morphs: dark charcoal-grey and bright red-chestnut",
            "Strictly diurnal (daytime hunter)",
            "Unusual vocal repertoire of 13 vocalizations including bird-like chirps"
        ],
        "size_and_weight": "Head-body: 53-77 cm; Weight: 3.5-7 kg",
        "geographic_range": "Central America and South America to central Argentina",
        "habitats": ["Dense Lowland Scrub", "Forest Margins", "Cerrado Savanna"],
        "diet": "Ground birds (chachalacas), rodents, snakes, and lizards",
        "behavior": "Diurnal ground stalker; moves through dense brush; highly vocal.",
        "discovery_rarity": "Rare",
        "xp_reward": 190,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/e/ea/Puma_yagouaroundi.jpg/1280px-Puma_yagouaroundi.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/e/ea/Puma_yagouaroundi.jpg/960px-Puma_yagouaroundi.jpg",
        "image_attribution": "Photo: Vassil / Wikimedia Commons (CC0)",
        "inaturalist_taxon_id": 42008,
        "gbif_taxon_key": 8802951,
        "similar_species": []
    },

    # --- LEOPARD CAT LINEAGE ---
    {
        "id": "otocolobus-manul",
        "common_name": "Pallas's Cat / Manul",
        "scientific_name": "Otocolobus manul",
        "subfamily": "Felinae",
        "lineage": "Leopard Cat",
        "genus": "Otocolobus",
        "conservation_status": "LC",
        "conservation_title": "Least Concern (IUCN Red List)",
        "is_wild": True,
        "description": "Adapted to the high-altitude, freezing steppes of Central Asia. Possesses the densest fur of any felid, low-set ears allowing it to peer over rock edges without being seen, and unique round pupils.",
        "distinguishing_characteristics": [
            "Low-set, widely spaced rounded ears on the sides of the flat head",
            "Circular pupils that contract into round dots rather than vertical slits",
            "Plush, frosted silvery coat protecting against subzero temperatures",
            "Short, heavily furred black-tipped tail"
        ],
        "size_and_weight": "Head-body: 46-65 cm; Weight: 2.5-4.5 kg",
        "geographic_range": "Central Asian steppes (Mongolia, Tibetan Plateau, Kazakhstan, Kyrgyzstan)",
        "habitats": ["High-altitude Steppe", "Rocky Scree", "Cold Arid Plateaus"],
        "diet": "Pikas, voles, small ground birds, and insects",
        "behavior": "Ambush hunter in rocky outcrops; low profile stalking; solitary.",
        "discovery_rarity": "Epic",
        "xp_reward": 280,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d6/Manoel.jpg/1280px-Manoel.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d6/Manoel.jpg/960px-Manoel.jpg",
        "image_attribution": "Photo: Sander van der Wel / Wikimedia Commons (CC BY-SA 2.0)",
        "inaturalist_taxon_id": 41981,
        "gbif_taxon_key": 2435017,
        "similar_species": []
    },
    {
        "id": "prionailurus-bengalensis",
        "common_name": "Leopard Cat",
        "scientific_name": "Prionailurus bengalensis",
        "subfamily": "Felinae",
        "lineage": "Leopard Cat",
        "genus": "Prionailurus",
        "conservation_status": "LC",
        "conservation_title": "Least Concern (IUCN Red List)",
        "is_wild": True,
        "description": "Small spotted wild cat widespread across South, Southeast, and East Asia. Wild progenitor of the modern domestic Bengal cat breed. An agile climber and capable swimmer.",
        "distinguishing_characteristics": [
            "Two conspicuous dark facial stripes running up from forehead to nape",
            "Yellow-ochre coat patterned with black rosettes and spots",
            "White muzzle, chin, and throat",
            "Adept swimmer and agile climber"
        ],
        "size_and_weight": "Head-body: 45-68 cm; Weight: 1.6-4 kg",
        "geographic_range": "Widespread across Asia from India to China, Korea, and Russian Far East",
        "habitats": ["Tropical Rainforest", "Temperate Forest", "Agricultural Scrub"],
        "diet": "Murid rodents, bats, small birds, reptiles, and amphibians",
        "behavior": "Nocturnal and solitary; often frequents oil palm and agricultural boundaries.",
        "discovery_rarity": "Uncommon",
        "xp_reward": 130,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/5/56/Prionailurus_bengalensis_bengalensis_2-D%C3%A9coupe.JPG/1280px-Prionailurus_bengalensis_bengalensis_2-D%C3%A9coupe.JPG",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/5/56/Prionailurus_bengalensis_bengalensis_2-D%C3%A9coupe.JPG/960px-Prionailurus_bengalensis_bengalensis_2-D%C3%A9coupe.JPG",
        "image_attribution": "Photo: Abujoy / Wikimedia Commons (CC BY-SA 3.0)",
        "inaturalist_taxon_id": 41997,
        "gbif_taxon_key": 2435181,
        "similar_species": []
    },
    {
        "id": "prionailurus-viverrinus",
        "common_name": "Fishing Cat",
        "scientific_name": "Prionailurus viverrinus",
        "subfamily": "Felinae",
        "lineage": "Leopard Cat",
        "genus": "Prionailurus",
        "conservation_status": "VU",
        "conservation_title": "Vulnerable (IUCN Red List)",
        "is_wild": True,
        "description": "A semiaquatic wetland specialist in South and Southeast Asia. Features partially webbed front paws, water-resistant double coat, and a habit of diving underwater to catch fish.",
        "distinguishing_characteristics": [
            "Partially webbed front paws powering aquatic propulsion",
            "Dense water-resistant undercoat preventing skin saturation",
            "Strong rudder-like muscular tail",
            "Taps water surfaces to mimic insects and draw fish within strike reach"
        ],
        "size_and_weight": "Head-body: 65-85 cm; Weight: 5-16 kg",
        "geographic_range": "Disjunct wetlands of South and Southeast Asia (India, Sri Lanka, Thailand)",
        "habitats": ["Mangrove Swamps", "Oxbow Lakes", "Marshlands", "Tidal Creeks"],
        "diet": "Fish (>75% of diet), crabs, water snakes, mollusks, and frogs",
        "behavior": "Semiaquatic hunter; swims long distances; predominantly nocturnal.",
        "discovery_rarity": "Rare",
        "xp_reward": 210,
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/f/f7/Prionailurus_viverrinus_01.jpg",
        "thumbnail_url": "https://upload.wikimedia.org/wikipedia/commons/f/f7/Prionailurus_viverrinus_01.jpg",
        "image_attribution": "Photo: Kelinahandbasket / Wikimedia Commons (CC BY 2.0)",
        "inaturalist_taxon_id": 41998,
        "gbif_taxon_key": 2435188,
        "similar_species": []
    },
    {
        "id": "prionailurus-planiceps",
        "common_name": "Flat-headed Cat",
        "scientific_name": "Prionailurus planiceps",
        "subfamily": "Felinae",
        "lineage": "Leopard Cat",
        "genus": "Prionailurus",
        "conservation_status": "EN",
        "conservation_title": "Endangered (Severe wetland habitat loss)",
        "is_wild": True,
        "description": "An extreme semiaquatic specialist of Sundaland peat swamps. Has an elongated skull with flattened forehead, close-set eyes, backward-pointing teeth, and non-retractile claws for gripping slippery fish.",
        "distinguishing_characteristics": [
            "Flattened elongated skull with eyes placed unusually forward and high",
            "Claws are non-retractile, remaining extended to grip slippery aquatic prey",
            "Sharp backward-pointing premolars tailored for gripping fish",
            "Reddish-brown crown with silver-frosted underside"
        ],
        "size_and_weight": "Head-body: 41-50 cm; Weight: 1.5-2.5 kg",
        "geographic_range": "Malay Peninsula, Borneo, and Sumatra",
        "habitats": ["Lowland Peat Swamp Forests", "Freshwater Oxbows"],
        "diet": "Fish, frogs, freshwater crustaceans, and rodents",
        "behavior": "Semiaquatic hunter; dives into river banks; critically threatened by drainage.",
        "discovery_rarity": "Legendary",
        "xp_reward": 420,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4e/Flat-headed_cat_1_Jim_Sanderson.JPG/1280px-Flat-headed_cat_1_Jim_Sanderson.JPG",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4e/Flat-headed_cat_1_Jim_Sanderson.JPG/960px-Flat-headed_cat_1_Jim_Sanderson.JPG",
        "image_attribution": "Photo: Jim Sanderson / Wikimedia Commons (CC BY-SA 3.0)",
        "inaturalist_taxon_id": 41999,
        "gbif_taxon_key": 2435187,
        "similar_species": []
    },
    {
        "id": "prionailurus-rubiginosus",
        "common_name": "Rusty-spotted Cat",
        "scientific_name": "Prionailurus rubiginosus",
        "subfamily": "Felinae",
        "lineage": "Leopard Cat",
        "genus": "Prionailurus",
        "conservation_status": "NT",
        "conservation_title": "Near Threatened (Smallest wild cat alongside black-footed cat)",
        "is_wild": True,
        "description": "Rivals the black-footed cat for the title of the world's smallest feline, weighing a mere 0.9 to 1.6 kg. Native to India, Sri Lanka, and Nepal, it features reddish rust-colored spots across its coat.",
        "distinguishing_characteristics": [
            "World's smallest wild cat (0.9-1.6 kg)",
            "Rust-colored reddish-brown oval spots over greyish-fawn coat",
            "Huge, piercing rounded eyes relative to face size",
            "Remarkable agility leaping between tree branches despite diminutive stature"
        ],
        "size_and_weight": "Head-body: 35-48 cm; Weight: 0.9-1.6 kg",
        "geographic_range": "India, Sri Lanka, and terrestrial foothills of Nepal",
        "habitats": ["Dry Deciduous Forest", "Rocky Scrub", "Agricultural Mosaic"],
        "diet": "Small rodents, tree frogs, geckos, and large crickets",
        "behavior": "Nocturnal and arboreal; extremely agile; elusive predator.",
        "discovery_rarity": "Epic",
        "xp_reward": 300,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/3e/Rusty_spotted_cat_1.jpg/1280px-Rusty_spotted_cat_1.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/3e/Rusty_spotted_cat_1.jpg/960px-Rusty_spotted_cat_1.jpg",
        "image_attribution": "Photo: Davidvraju / Wikimedia Commons (CC BY-SA 4.0)",
        "inaturalist_taxon_id": 41996,
        "gbif_taxon_key": 2435182,
        "similar_species": []
    },

    # --- DOMESTIC CAT LINEAGE ---
    {
        "id": "felis-catus",
        "common_name": "Domestic Cat",
        "scientific_name": "Felis catus",
        "subfamily": "Felinae",
        "lineage": "Domestic Cat",
        "genus": "Felis",
        "conservation_status": "DOMESTIC",
        "conservation_title": "Domesticated Species",
        "is_wild": False,
        "description": "The world's most widespread felid, living in companionship with humanity for over 9,500 years. Descended from the African wildcat, it displays hundreds of coat variations, colors, and breeds.",
        "distinguishing_characteristics": [
            "Immense coat diversity (tabby, solid, calico, colorpoint, longhair)",
            "Slit pupils providing high dynamic range vision in shifting light",
            "Righting reflex enabled by flexible spine with 30 vertebrae",
            "Expressive vocalizations adapted specifically for human communication"
        ],
        "size_and_weight": "Head-body: 46-51 cm; Weight: 3.5-5.5 kg (large breeds up to 11 kg)",
        "geographic_range": "Global distribution across human settlements on every continent",
        "habitats": ["Human Settlements", "Homes", "Farms", "Urban Landscapes"],
        "diet": "Commercial feline diet or small rodents, birds, and insects",
        "behavior": "Crepuscular; social flexibility; territorial scent marking.",
        "discovery_rarity": "Common",
        "xp_reward": 50,
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/2/25/Siam_lilacpoint.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/2/25/Siam_lilacpoint.jpg/960px-Siam_lilacpoint.jpg",
        "image_attribution": "Photo: Karin Langner-Bahmann, upload von Martin Bahmann / Wikimedia Commons (CC BY-SA 3.0)",
        "inaturalist_taxon_id": 118552,
        "gbif_taxon_key": 2435035,
        "similar_species": [
            {
                "slug": "felis-silvestris",
                "common_name": "European Wildcat",
                "differentiator": "European wildcats have thicker club-ended blunt tails with crisp black rings and broader jaws."
            },
            {
                "slug": "felis-lybica",
                "common_name": "African Wildcat",
                "differentiator": "African wildcats have reddish-orange backs to their ears and slightly longer legs with an upright stance."
            }
        ]
    },
    {
        "id": "felis-silvestris",
        "common_name": "European Wildcat",
        "scientific_name": "Felis silvestris",
        "subfamily": "Felinae",
        "lineage": "Domestic Cat",
        "genus": "Felis",
        "conservation_status": "LC",
        "conservation_title": "Least Concern (IUCN Red List)",
        "is_wild": True,
        "description": "Inhabits broadleaf and mixed forests across Europe. Characterized by its dense grey-brown coat, broad skull, and a bushy, club-shaped tail with crisp black rings and a blunt black tip.",
        "distinguishing_characteristics": [
            "Thick, blunt-ended cylindrical tail with 3-5 distinct black rings",
            "Muted grey-brown coat without white mittens or patches",
            "Significantly wider skull and brain volume than domestic cats",
            "Secretive woodland habit avoiding human settlements"
        ],
        "size_and_weight": "Head-body: 45-80 cm; Weight: 3-8 kg",
        "geographic_range": "Central, Western, and Southern Europe, Caucasus, and Scottish Highlands",
        "habitats": ["Deciduous & Mixed Forests", "Mediterranean Maquis"],
        "diet": "Small rodents (voles, mice) and European rabbits",
        "behavior": "Nocturnal and solitary; threatened by hybridization with feral domestic cats.",
        "discovery_rarity": "Rare",
        "xp_reward": 175,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d0/Felis_silvestris_silvestris_Luc_Viatour.jpg/1280px-Felis_silvestris_silvestris_Luc_Viatour.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d0/Felis_silvestris_silvestris_Luc_Viatour.jpg/960px-Felis_silvestris_silvestris_Luc_Viatour.jpg",
        "image_attribution": "Photo: Lviatour / Wikimedia Commons (CC BY-SA 3.0)",
        "inaturalist_taxon_id": 41982,
        "gbif_taxon_key": 2435041,
        "similar_species": [
            {
                "slug": "felis-catus",
                "common_name": "Domestic Cat",
                "differentiator": "Domestic tabbies have pointed, tapering tails, thinner coats, and often white markings."
            }
        ]
    },
    {
        "id": "felis-lybica",
        "common_name": "African Wildcat",
        "scientific_name": "Felis lybica",
        "subfamily": "Felinae",
        "lineage": "Domestic Cat",
        "genus": "Felis",
        "conservation_status": "LC",
        "conservation_title": "Least Concern (IUCN Red List)",
        "is_wild": True,
        "description": "The biological direct ancestor of all domestic cats. Native to Africa, the Arabian Peninsula, and the Middle East, it is distinguished by rich reddish-ochre coloring on the back of its ears.",
        "distinguishing_characteristics": [
            "Conspicuous reddish-ochre color on the back of both ears",
            "Tapering tail with 2-3 dark rings and a black tip",
            "Longer legs giving an upright, dignified standing and sitting posture",
            "Sandy-buff camouflage matching arid savannas"
        ],
        "size_and_weight": "Head-body: 45-75 cm; Weight: 3-6.5 kg",
        "geographic_range": "Throughout Africa except central rainforests, Arabian Peninsula, Middle East",
        "habitats": ["Savanna", "Semi-desert", "Scrubland", "Open Woodland"],
        "diet": "Rodents, birds, small reptiles, and scorpions",
        "behavior": "Nocturnal and solitary; acute hearing and sudden pounces.",
        "discovery_rarity": "Uncommon",
        "xp_reward": 120,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f6/Southern_African_Wildcat_%28Felis_sylvestris_cafra%29_female_..._%28captive_specimen%29_%2839789072173%29.jpg/1280px-Southern_African_Wildcat_%28Felis_sylvestris_cafra%29_female_..._%28captive_specimen%29_%2839789072173%29.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f6/Southern_African_Wildcat_%28Felis_sylvestris_cafra%29_female_..._%28captive_specimen%29_%2839789072173%29.jpg/960px-Southern_African_Wildcat_%28Felis_sylvestris_cafra%29_female_..._%28captive_specimen%29_%2839789072173%29.jpg",
        "image_attribution": "Photo: Bernard DUPONT from FRANCE / Wikimedia Commons (CC BY-SA 2.0)",
        "inaturalist_taxon_id": 1059954,
        "gbif_taxon_key": 10839886,
        "similar_species": []
    },
    {
        "id": "felis-chaus",
        "common_name": "Jungle Cat / Reed Cat",
        "scientific_name": "Felis chaus",
        "subfamily": "Felinae",
        "lineage": "Domestic Cat",
        "genus": "Felis",
        "conservation_status": "LC",
        "conservation_title": "Least Concern (IUCN Red List)",
        "is_wild": True,
        "description": "A large, long-legged member of the genus Felis inhabiting wetlands and reed beds from Egypt across South Asia to southern China. Has small black ear tufts and an unspotted sandy coat.",
        "distinguishing_characteristics": [
            "Small black hair tufts (~1.5 cm) on the tips of the ears",
            "Long legs and relatively short tail (roughly one-third of body length)",
            "Uniform sandy-grey to yellowish-brown unspotted coat in adults",
            "High affinity for riverine reed beds and swamp edges"
        ],
        "size_and_weight": "Head-body: 59-76 cm; Weight: 4-16 kg",
        "geographic_range": "Nile Delta, Middle East, Central Asia, Indian Subcontinent, Southeast Asia",
        "habitats": ["Reed Marshes", "Riverine Scrub", "Swamps", "Agricultural Ditches"],
        "diet": "Rodents, waterbirds, hares, frogs, and fish",
        "behavior": "Diurnal and crepuscular; stalks along water channels; jumps to catch flushed birds.",
        "discovery_rarity": "Uncommon",
        "xp_reward": 130,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/2/24/FelisChausMunsiari1.jpg/1280px-FelisChausMunsiari1.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/2/24/FelisChausMunsiari1.jpg/960px-FelisChausMunsiari1.jpg",
        "image_attribution": "Photo: L. Shyamal / Wikimedia Commons (CC BY-SA 3.0)",
        "inaturalist_taxon_id": 41980,
        "gbif_taxon_key": 2435040,
        "similar_species": [
            {
                "slug": "caracal-caracal",
                "common_name": "Caracal",
                "differentiator": "Caracals are larger, deeper reddish in color, with much longer (up to 5 cm) ear tufts."
            }
        ]
    },
    {
        "id": "felis-margarita",
        "common_name": "Sand Cat",
        "scientific_name": "Felis margarita",
        "subfamily": "Felinae",
        "lineage": "Domestic Cat",
        "genus": "Felis",
        "conservation_status": "LC",
        "conservation_title": "Least Concern (IUCN Red List)",
        "is_wild": True,
        "description": "The only true desert-specialist felid, inhabiting hyper-arid dune expanses of the Sahara and Arabian deserts. Its paw pads are thickly carpeted with fur to prevent heat burns and leave zero tracks.",
        "distinguishing_characteristics": [
            "Paws densely covered in thick dark fur, leaving no discernible tracks in loose sand",
            "Broad flat head with large, wide-set triangular ears detecting underground sound",
            "Sandy-buff coloration providing total camouflage among desert dunes",
            "Can survive indefinitely without open drinking water, deriving moisture from prey"
        ],
        "size_and_weight": "Head-body: 39-52 cm; Weight: 1.5-3.4 kg",
        "geographic_range": "Sahara Desert of North Africa, Arabian Peninsula, Karakum and Kyzylkum deserts",
        "habitats": ["Sand Dunes", "Rocky Desert Pavements", "Dry Oases"],
        "diet": "Desert rodents (gerbils, spiny mice), desert lizards, vipers, and insects",
        "behavior": "Nocturnal desert specialist; rests in excavated burrows by day; crouched low gait.",
        "discovery_rarity": "Rare",
        "xp_reward": 200,
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/e/e9/Persian_sand_CAT.jpg",
        "thumbnail_url": "https://upload.wikimedia.org/wikipedia/commons/e/e9/Persian_sand_CAT.jpg",
        "image_attribution": "Photo: Payman sazesh / Wikimedia Commons (CC BY-SA 3.0)",
        "inaturalist_taxon_id": 41983,
        "gbif_taxon_key": 2435039,
        "similar_species": []
    },
    {
        "id": "felis-nigripes",
        "common_name": "Black-footed Cat",
        "scientific_name": "Felis nigripes",
        "subfamily": "Felinae",
        "lineage": "Domestic Cat",
        "genus": "Felis",
        "conservation_status": "VU",
        "conservation_title": "Vulnerable (The most lethal feline hunter on Earth)",
        "is_wild": True,
        "description": "Africa's smallest wild cat and biologically the world's deadliest feline with an unprecedented 60% hunting success rate. Makes a kill every 50 minutes throughout the night to sustain its high metabolism.",
        "distinguishing_characteristics": [
            "Soles of paws and pads are entirely pitch black",
            "Tawny coat densely patterned with bold black spots and distinct neck rings",
            "World's highest feline hunting success rate (60%)",
            "Consumes 250 g of meat every night (one-sixth of its total body mass)"
        ],
        "size_and_weight": "Head-body: 36-43 cm; Weight: 1.0-2.4 kg",
        "geographic_range": "Arid zones of Southern Africa (South Africa, Namibia, Botswana)",
        "habitats": ["Short Grasslands", "Karoo Scrubland", "Kalahari Sandveld"],
        "diet": "Small mammals (elephant shrews, mice), small ground birds, and insects",
        "behavior": "Nocturnal sprinter and stalker; walks up to 20 km in a single night searching burrows.",
        "discovery_rarity": "Epic",
        "xp_reward": 260,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/da/Zoo_Wuppertal_Schwarzfusskatze.jpg/1280px-Zoo_Wuppertal_Schwarzfusskatze.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/da/Zoo_Wuppertal_Schwarzfusskatze.jpg/960px-Zoo_Wuppertal_Schwarzfusskatze.jpg",
        "image_attribution": "Photo: Patrick Ch. Apfeld, derivative editing by Poke2001 / Wikimedia Commons (CC BY 3.0)",
        "inaturalist_taxon_id": 41984,
        "gbif_taxon_key": 2435043,
        "similar_species": []
    },
    {
        "id": "felis-bieti",
        "common_name": "Chinese Mountain Cat",
        "scientific_name": "Felis bieti",
        "subfamily": "Felinae",
        "lineage": "Domestic Cat",
        "genus": "Felis",
        "conservation_status": "VU",
        "conservation_title": "Vulnerable (Endemic to the Tibetan Plateau)",
        "is_wild": True,
        "description": "The only cat species endemic entirely to China, restricted to the northeastern edge of the Tibetan Plateau. Has dense sandy-grey fur, small ear tufts, and a ringed tail with a dark tip.",
        "distinguishing_characteristics": [
            "Endemic strictly to the high-elevation Qinghai-Tibetan Plateau (2,800-4,100 m)",
            "Thick sandy-grey winter coat with faint horizontal stripes",
            "Small dark-red ear tufts (~2 cm)",
            "Specialized predator of plateau zokors and pikas"
        ],
        "size_and_weight": "Head-body: 68-84 cm; Weight: 5.5-9 kg",
        "geographic_range": "Northeastern Tibetan Plateau in Qinghai and Sichuan, China",
        "habitats": ["Alpine Meadows", "High-altitude Shrubland", "Plateau Steppe"],
        "diet": "Plateau zokors (subterranean rodents), pikas, and birds",
        "behavior": "Nocturnal and crepuscular; listens at zokor burrow mounds before excavating.",
        "discovery_rarity": "Legendary",
        "xp_reward": 400,
        "image_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/41/Chinese_Mountain_Cat_%28Felis_Bieti%29_in_XiNing_Wild_Zoo_2.jpg/1280px-Chinese_Mountain_Cat_%28Felis_Bieti%29_in_XiNing_Wild_Zoo_2.jpg",
        "thumbnail_url": "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/41/Chinese_Mountain_Cat_%28Felis_Bieti%29_in_XiNing_Wild_Zoo_2.jpg/960px-Chinese_Mountain_Cat_%28Felis_Bieti%29_in_XiNing_Wild_Zoo_2.jpg",
        "image_attribution": "Photo: 西宁野生动物园 / Wikimedia Commons (CC BY-SA 3.0)",
        "inaturalist_taxon_id": 41975,
        "gbif_taxon_key": 2435038,
        "similar_species": []
    }
]

# --- CATALOG ADDITIONS (reviewed data; edit here, then regenerate) ---

TAXONOMY = {'authority': 'IUCN/SSC Cat Specialist Group',
 'reference': 'Kitchener A.C. et al. (2017). A revised taxonomy of the Felidae: The final report of the Cat '
              'Classification Task Force of the IUCN/SSC Cat Specialist Group. Cat News Special Issue 11.',
 'year': 2017,
 'url': 'https://www.catsg.org/',
 'taxonomy_note': 'The 41 recognised extant felid species comprise 40 wild species plus the domestic cat (Felis '
                  'catus). This follows the 2017 CatSG revision; it is a documented snapshot, not a permanent '
                  'universal constant.',
 'breed_registry': {'name': "Cat Fanciers' Association (CFA)",
                    'url': 'https://cfa.org/breeds/',
                    'verification': 'Each breed profile URL was fetched and its page title checked on 2026-10-25.',
                    'note': 'TICA and FIFe recognise partly different breed lists. Felineye uses CFA as the single '
                            'documented registry for this catalogue.'},
 'breed_note': 'Breed names are not scientific taxa. Every breed is assigned to Felis catus and excluded from '
               'species counts.',
 'hybrid_note': 'Hybrids are listed separately for completeness and are excluded from species and breed counts.',
 'updated': '2026-10-25'}

NEW_SPECIES = [{'id': 'leopardus-tigrinus',
  'common_name': 'Oncilla / Northern Tiger Cat',
  'scientific_name': 'Leopardus tigrinus',
  'subfamily': 'Felinae',
  'lineage': 'Ocelot',
  'genus': 'Leopardus',
  'conservation_status': 'VU',
  'conservation_title': 'Vulnerable (IUCN Red List)',
  'is_wild': True,
  'description': 'The oncilla, also called the northern tiger cat, is a small spotted cat of Central America and the '
                 'Amazon basin. Its slender build, narrow muzzle and open rosettes separate it from the larger '
                 'ocelot, while genetic work continues to revise the boundaries of the Leopardus tigrinus complex.',
  'distinguishing_characteristics': ['Small, slender build with a narrow muzzle and long tail',
                                     'Open black rosettes on a tawny to ochre ground colour',
                                     'Two dark bands across the chest and sides of the neck',
                                     'Nocturnal and partly arboreal, using trees for rest and hunting'],
  'size_and_weight': 'Head-body: 38-59 cm; Tail: 20-42 cm; Weight: 1.5-3 kg',
  'geographic_range': 'Disjunct populations in Costa Rica and Panama; Amazon basin and Cerrado of northern and '
                      'central Brazil',
  'habitats': ['Tropical Moist Forest', 'Montane Cloud Forest', 'Cerrado Savanna', 'Secondary Woodland'],
  'diet': 'Small rodents, lizards, birds, tree frogs, and insects',
  'behavior': 'Nocturnal and crepuscular; solitary and agile in trees; often rests in dense cover.',
  'discovery_rarity': 'Rare',
  'xp_reward': 220,
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/4/4b/Snethlage%27s_Tigrina_imported_from_iNaturalist_photo_354017009_on_2_August_2024_%28cropped%29.jpg',
  'thumbnail_url': 'https://upload.wikimedia.org/wikipedia/commons/4/4b/Snethlage%27s_Tigrina_imported_from_iNaturalist_photo_354017009_on_2_August_2024_%28cropped%29.jpg',
  'image_attribution': 'Photo: (c) Thomaz de Carvalho Callado, some rights reserved (CC BY) / Wikimedia Commons (CC '
                       'BY 4.0)',
  'similar_species': [{'slug': 'leopardus-wiedii',
                       'common_name': 'Margay',
                       'differentiator': 'Margays are similar in size but have larger eyes, broader rosettes, and '
                                         'more fully arboreal habits.'},
                      {'slug': 'leopardus-pardalis',
                       'common_name': 'Ocelot',
                       'differentiator': 'Ocelots are noticeably larger and heavier with denser, more complex '
                                         'rosettes.'}],
  'provenance': {'taxonomy': 'IUCN/SSC Cat Specialist Group (Kitchener et al. 2017)',
                 'image_source': 'Wikimedia Commons',
                 'note': 'External taxon identifiers omitted because iNaturalist and GBIF currently split the L. '
                         'tigrinus complex differently from the 2017 CatSG treatment.'}},
 {'id': 'leopardus-guttulus',
  'common_name': 'Southern Tigrina / Southern Tiger Cat',
  'scientific_name': 'Leopardus guttulus',
  'subfamily': 'Felinae',
  'lineage': 'Ocelot',
  'genus': 'Leopardus',
  'conservation_status': 'VU',
  'conservation_title': 'Vulnerable (IUCN Red List)',
  'is_wild': True,
  'description': 'The southern tigrina is a small spotted cat of the Atlantic Forest and adjacent savannas in '
                 'southern Brazil, Paraguay and northeastern Argentina. It was separated from the oncilla on genetic '
                 'evidence and is extremely difficult to tell apart by coat alone.',
  'distinguishing_characteristics': ['Yellowish-ochre coat with open black rosettes',
                                     'Slightly darker and larger-rosetted than the oncilla, with a shorter tail',
                                     'Adults weigh roughly 1.9-2.4 kg',
                                     'Inhabits dense tropical and subtropical forest as well as open savanna'],
  'size_and_weight': 'Weight: 1.9-2.4 kg (adult); body length comparable to the oncilla',
  'geographic_range': 'Atlantic Forest from Minas Gerais and Goiás south through eastern Paraguay to northeastern '
                      'Argentina',
  'habitats': ['Atlantic Forest', 'Subtropical Rainforest', 'Deciduous Forest', 'Open Savanna'],
  'diet': 'Small mammals (mostly under 100 g), birds, and lizards',
  'behavior': 'Nocturnal and solitary; competes with the ocelot where their ranges overlap.',
  'discovery_rarity': 'Rare',
  'xp_reward': 240,
  'image_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/4/43/Gato-do-mato-pequeno-REBIO_Municipal_da_Serra_do_Japi-Marcelo_Figueiroa%28001%29.jpg/1280px-Gato-do-mato-pequeno-REBIO_Municipal_da_Serra_do_Japi-Marcelo_Figueiroa%28001%29.jpg',
  'thumbnail_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/4/43/Gato-do-mato-pequeno-REBIO_Municipal_da_Serra_do_Japi-Marcelo_Figueiroa%28001%29.jpg/960px-Gato-do-mato-pequeno-REBIO_Municipal_da_Serra_do_Japi-Marcelo_Figueiroa%28001%29.jpg',
  'image_attribution': 'Photo: Marcelo Figueiroa / Wikimedia Commons (CC BY-SA 4.0)',
  'similar_species': [{'slug': 'leopardus-tigrinus',
                       'common_name': 'Oncilla',
                       'differentiator': 'Oncillas are slightly smaller and paler with a longer tail; genetic '
                                         'evidence, not coat pattern, is the reliable separator.'},
                      {'slug': 'leopardus-geoffroyi',
                       'common_name': "Geoffroy's Cat",
                       'differentiator': "Geoffroy's cats are more uniform in colour with small, evenly spaced spots "
                                         'rather than open rosettes.'}],
  'provenance': {'taxonomy': 'IUCN/SSC Cat Specialist Group (Kitchener et al. 2017)',
                 'image_source': 'Wikimedia Commons',
                 'note': 'External taxon identifiers omitted because iNaturalist and GBIF currently split the L. '
                         'tigrinus complex differently from the 2017 CatSG treatment.'}},
 {'id': 'leopardus-colocolo',
  'common_name': 'Pampas Cat',
  'scientific_name': 'Leopardus colocolo',
  'subfamily': 'Felinae',
  'lineage': 'Ocelot',
  'genus': 'Leopardus',
  'conservation_status': 'NT',
  'conservation_title': 'Near Threatened (IUCN Red List)',
  'is_wild': True,
  'description': 'The Pampas cat is a small, thick-furred wild cat of South American grasslands, shrublands and '
                 'Andean slopes. Its coat varies strongly across its range, but all forms show two dark cheek lines '
                 'and a bushy, ringed tail.',
  'distinguishing_characteristics': ['Stocky build with a broad face and bushy tail',
                                     'Two dark lines on each cheek',
                                     'Highly variable pelage, from spotted to almost plain',
                                     'Occurs from lowland grasslands to Andean páramo at 5,000 m'],
  'size_and_weight': 'Head-body: 46-75 cm; Tail: 23-29 cm',
  'geographic_range': 'Argentina, Uruguay, Paraguay, Bolivia, Brazil, Chile, Peru, Ecuador, and possibly '
                      'southwestern Colombia',
  'habitats': ['Pampas Grassland', 'Patagonian Steppe', 'Andean Páramo', 'Dry Forest', 'Shrubland'],
  'diet': 'Small rodents, birds, and lizards',
  'behavior': 'Mostly nocturnal and terrestrial; uses dense grass and rocks for cover.',
  'discovery_rarity': 'Rare',
  'xp_reward': 230,
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/0/09/Lydekker_-_Colocolo.JPG',
  'thumbnail_url': 'https://upload.wikimedia.org/wikipedia/commons/0/09/Lydekker_-_Colocolo.JPG',
  'image_attribution': 'Photo: Wyman & Sons Limited / Wikimedia Commons (Public domain)',
  'similar_species': [{'slug': 'leopardus-jacobita',
                       'common_name': 'Andean Mountain Cat',
                       'differentiator': 'Andean mountain cats have a longer, ringed tail and live at higher, '
                                         'rockier elevations.'},
                      {'slug': 'leopardus-geoffroyi',
                       'common_name': "Geoffroy's Cat",
                       'differentiator': "Geoffroy's cats are smaller, more uniform in coat, and lack the two cheek "
                                         'lines.'}],
  'provenance': {'taxonomy': 'IUCN/SSC Cat Specialist Group (Kitchener et al. 2017)',
                 'image_source': 'Wikimedia Commons',
                 'note': 'The 2017 CatSG treatment keeps L. pajeros and L. braccatus within Leopardus colocolo; some '
                         'external databases split them.'}},
 {'id': 'prionailurus-javanensis',
  'common_name': 'Sunda Leopard Cat',
  'scientific_name': 'Prionailurus javanensis',
  'subfamily': 'Felinae',
  'lineage': 'Leopard Cat',
  'genus': 'Prionailurus',
  'conservation_status': 'LC',
  'conservation_title': 'Least Concern (IUCN Red List, assessed under Leopard Cat P. bengalensis)',
  'is_wild': True,
  'description': 'The Sunda leopard cat is a small spotted cat of Sumatra, Borneo, Java, Bali and the Philippines, '
                 'recognised as distinct from the mainland leopard cat. It is slender and long-legged, with small '
                 'dark spots and a tail about half its head-body length.',
  'distinguishing_characteristics': ['Small brown spots on grey-brown to ochre fur',
                                     'Two dark stripes from the eyes to the ears and white muzzle markings',
                                     'Long legs with well-developed toe webbing',
                                     'Tail about 40-50% of head-body length'],
  'size_and_weight': 'Head-body: 38.8-66 cm; Weight: 0.55-3.8 kg',
  'geographic_range': 'Sumatra, Borneo, Java, Bali, Tebingtinggi, Palawan, Negros, Cebu and Panay',
  'habitats': ['Lowland Tropical Evergreen Forest',
               'Secondary Forest',
               'Rubber and Oil Palm Plantations',
               'Agricultural Edges'],
  'diet': 'Small mammals, birds, lizards, frogs, and insects',
  'behavior': 'Nocturnal and solitary; terrestrial but climbs well and often hunts near water.',
  'discovery_rarity': 'Uncommon',
  'xp_reward': 150,
  'image_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/b/bd/Sunda_Leopard_Cat_0A2A1305.jpg/1280px-Sunda_Leopard_Cat_0A2A1305.jpg',
  'thumbnail_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/b/bd/Sunda_Leopard_Cat_0A2A1305.jpg/960px-Sunda_Leopard_Cat_0A2A1305.jpg',
  'image_attribution': 'Photo: JJ Harrison / Wikimedia Commons (CC BY-SA 3.0)',
  'similar_species': [{'slug': 'prionailurus-bengalensis',
                       'common_name': 'Leopard Cat',
                       'differentiator': 'Mainland leopard cats are almost identical in appearance; geographic range '
                                         'is the most reliable distinction.'},
                      {'slug': 'prionailurus-viverrinus',
                       'common_name': 'Fishing Cat',
                       'differentiator': 'Fishing cats are larger and stockier with partly webbed feet and a strong '
                                         'association with wetlands.'}],
  'provenance': {'taxonomy': 'IUCN/SSC Cat Specialist Group (Kitchener et al. 2017)',
                 'image_source': 'Wikimedia Commons',
                 'note': 'IUCN does not assess P. javanensis separately; its status follows the Least Concern '
                         'assessment of the Leopard Cat complex. GBIF currently treats the name as a synonym, so no '
                         'GBIF key is stored.'}}]

BREEDS = [{'id': 'ragdoll',
  'common_name': 'Ragdoll',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/ragdoll/',
  'origin': 'United States',
  'development': 'Behavioral mutation in a crossbreed, presumed to be between the Persian or Turkish Angora and the '
                 'Birman or Burmese',
  'body_type': 'Cobby',
  'coat_length': 'Long',
  'coat_pattern': 'Colorpoint, mitted, or bicolor',
  'description': 'The Ragdoll is a breed of cat with a distinct colorpoint coat and blue eyes. Its morphology is '
                 'large and weighty, and it has a semi-long and silky soft coat.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/6/64/Ragdoll_from_Gatil_Ragbelas.jpg',
  'thumbnail_url': 'https://upload.wikimedia.org/wikipedia/commons/6/64/Ragdoll_from_Gatil_Ragbelas.jpg',
  'image_attribution': 'Photo: Simone Johnsson / Wikimedia Commons (CC BY-SA 2.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/ragdoll/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Ragdoll',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'persian',
  'common_name': 'Persian',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/persian/',
  'origin': 'Greater Iran',
  'development': 'Natural, but some crossbreeding with the Turkish Angora',
  'body_type': 'Cobby',
  'coat_length': 'Long',
  'coat_pattern': 'All but colorpoint',
  'description': 'The Persian cat, also known as the Persian Longhair or simply Persian, is a long-haired '
                 'traditional breed of cat characterised by a round face and petite, but not flat and not smashed '
                 'in, muzzle. The short flat nose was created in the US from in-breeding and causes breathing '
                 'difficulties in the breed, whereas the traditional Persian breed has a petite nose which enables '
                 'them to breathe without difficulties.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/8/81/Persialainen.jpg',
  'thumbnail_url': 'https://upload.wikimedia.org/wikipedia/commons/8/81/Persialainen.jpg',
  'image_attribution': 'Photo: The original uploader was Lajoma at Finnish Wikipedia. / Wikimedia Commons (CC BY-SA '
                       '3.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/persian/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Persian_cat',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'siamese',
  'common_name': 'Siamese',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/siamese/',
  'origin': 'Developed in United States and Europe; foundation stock from Thailand',
  'development': 'Mutation of the Thai',
  'body_type': 'Oriental',
  'coat_length': 'Short',
  'coat_pattern': 'Colorpoint',
  'description': 'The Siamese cat is one of the first distinctly recognised breeds of domestic cat. It is '
                 'selectively bred since the end of the 19th-century from the Wichianmat landrace, one of several '
                 'varieties of cats native to Thailand, and is pedigreed in all major cat fancier and breeder '
                 'organisations.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/1/16/Siamese_cat_Vaillante.JPG',
  'thumbnail_url': 'https://upload.wikimedia.org/wikipedia/commons/1/16/Siamese_cat_Vaillante.JPG',
  'image_attribution': 'Photo: Meekahoo / Wikimedia Commons (CC BY-SA 3.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/siamese/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Siamese_cat',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'maine-coon',
  'common_name': 'Maine Coon',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/maine-coon/',
  'origin': 'United States',
  'development': 'Natural, crossbreed',
  'body_type': 'Large',
  'coat_length': 'Semi-long/long',
  'coat_pattern': 'All Western',
  'description': 'The Maine Coon is a large domesticated cat breed. The breed is selectively bred from one of the '
                 'oldest landraces in North America, and is pedigreed in all major cat registries worldwide.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/8/87/M%C3%A2le_Black_Silver_Blotched_Tabby.jpeg',
  'thumbnail_url': 'https://upload.wikimedia.org/wikipedia/commons/8/87/M%C3%A2le_Black_Silver_Blotched_Tabby.jpeg',
  'image_attribution': 'Wikimedia Commons (CC BY-SA 4.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/maine-coon/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Maine_Coon',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'bengal',
  'common_name': 'Bengal',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/bengal/',
  'origin': 'Developed in United States, but created in Asia',
  'development': "Hybrid of the Abyssinian and Egyptian Mau × leopard cat (''Prionailurus bengalensis'')",
  'body_type': 'Large',
  'coat_length': 'Short',
  'coat_pattern': 'Spotted, marbled, or rosetted',
  'description': 'The Bengal cat is a breed of hybrid cat created from crossbreeding an Asian leopard cat to '
                 'domestic cats, especially the spotted tabby Egyptian Mau. Bengals have varying appearances.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/b/ba/Paintedcats_Red_Star_standing.jpg',
  'thumbnail_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/b/ba/Paintedcats_Red_Star_standing.jpg/960px-Paintedcats_Red_Star_standing.jpg',
  'image_attribution': 'Photo: User:Lightburst / Wikimedia Commons (CC BY-SA 4.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/bengal/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Bengal_cat',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'sphynx',
  'common_name': 'Sphynx',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/sphynx/',
  'origin': 'Canada, Europe',
  'development': 'Mutation',
  'body_type': 'Oriental',
  'coat_length': 'Hairless',
  'coat_pattern': 'All',
  'description': 'The Sphynx cat also known as the Canadian Sphynx, is a breed of cat known for its lack of fur. '
                 'Hairlessness in cats is a naturally occurring genetic mutation, and the Sphynx was developed '
                 'through selective breeding of these animals, starting in the 1960s.',
  'image_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/8/89/Sphynx_-_cat._img_031.jpg/1280px-Sphynx_-_cat._img_031.jpg',
  'thumbnail_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/8/89/Sphynx_-_cat._img_031.jpg/960px-Sphynx_-_cat._img_031.jpg',
  'image_attribution': 'Photo: Dmitry Makeev / Wikimedia Commons (CC BY-SA 4.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/sphynx/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Sphynx_cat',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'british-shorthair',
  'common_name': 'British Shorthair',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/british-shorthair/',
  'origin': 'United Kingdom (England)',
  'development': 'Natural',
  'body_type': 'Cobby',
  'coat_length': 'Short',
  'coat_pattern': 'All',
  'description': 'The British Shorthair is the pedigree version of the landrace of British domestic cat, with a '
                 'distinctively stocky body, thick coat, and broad face. The most familiar colour variant is the '
                 '"British Blue", with a solid grey-blue coat, copper-coloured eyes, and a medium-sized tail.',
  'image_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/2/2d/Mystica_from_British_Empire_Cattery.jpg/1280px-Mystica_from_British_Empire_Cattery.jpg',
  'thumbnail_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/2/2d/Mystica_from_British_Empire_Cattery.jpg/960px-Mystica_from_British_Empire_Cattery.jpg',
  'image_attribution': 'Photo: BritishEmpire / Wikimedia Commons (CC BY-SA 3.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/british-shorthair/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/British_Shorthair',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'scottish-fold',
  'common_name': 'Scottish Fold',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/scottish-fold/',
  'origin': 'United Kingdom (Scotland)',
  'development': 'Mutation of the bones and cartilage of the ears',
  'body_type': 'Cobby',
  'coat_length': 'Short/long',
  'coat_pattern': 'All',
  'description': 'The Scottish Fold is a breed of domestic cat characterised by a naturally occurring autosomal '
                 'dominant mutation associated with feline osteochondrodysplasia (FOCD). This genetic health '
                 "condition affects cartilage development throughout the body and produces the breed's defining "
                 'feature: ears that "fold" forward and down towards the front of the head, contributing to its '
                 'often described “owl-like” appearance.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/b/ba/Scottish_Fold_-_CFF_cat_show_Heinola_2008-05-03_IMG_7882.JPG',
  'thumbnail_url': 'https://upload.wikimedia.org/wikipedia/commons/b/ba/Scottish_Fold_-_CFF_cat_show_Heinola_2008-05-03_IMG_7882.JPG',
  'image_attribution': 'Photo: Heikki Siltala / Wikimedia Commons (CC BY 3.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/scottish-fold/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Scottish_Fold',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'abyssinian',
  'common_name': 'Abyssinian',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/abyssinian/',
  'origin': 'Unspecified, but somewhere in Afro-Asia, likely Ethiopia',
  'development': 'Natural',
  'body_type': 'Semi-foreign',
  'coat_length': 'Short',
  'coat_pattern': 'Ticked tabby',
  'description': 'The Abyssinian, colloquially known as the Aby, is a standardised breed of cat with a distinctive '
                 '"ticked" tabby coat, in which individual agouti hairs are banded with different colours. The '
                 "breed's distinctive appearance, seeming long, lean and finely coloured compared to other cats, has "
                 'been analogised to that of human fashion models.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/9/9b/Gustav_chocolate.jpg',
  'thumbnail_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/9/9b/Gustav_chocolate.jpg/960px-Gustav_chocolate.jpg',
  'image_attribution': 'Photo: Karin Langner-Bahmann / Wikimedia Commons (CC BY-SA 3.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/abyssinian/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Abyssinian_cat',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'american-shorthair',
  'common_name': 'American Shorthair',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/american-shorthair/',
  'origin': 'United States',
  'development': 'Natural',
  'body_type': 'Cobby',
  'coat_length': 'Short',
  'coat_pattern': 'All',
  'description': 'The American Shorthair (ASH) is a breed of domestic cat believed to be descended from European '
                 'cats brought to North America by early settlers to protect valuable cargo from mice and rats. '
                 "According to the Cat Fanciers' Association (CFA), it was the eighth-most-popular pedigreed cat in "
                 'the world for 2020.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/2/2a/Jewelkatz_Romeo_Of_Stalker-Bars.jpg',
  'thumbnail_url': 'https://upload.wikimedia.org/wikipedia/commons/2/2a/Jewelkatz_Romeo_Of_Stalker-Bars.jpg',
  'image_attribution': 'Photo: odin_aka_zero-one / Wikimedia Commons (CC BY-SA 3.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/american-shorthair/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/American_Shorthair',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'balinese',
  'common_name': 'Balinese',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/balinese/',
  'origin': 'Developed in United States; foundation stock from Thailand',
  'development': 'Mutation of the Siamese',
  'body_type': 'Semi-foreign',
  'coat_length': 'Long',
  'coat_pattern': 'Colorpoint',
  'description': 'The Balinese is a long-haired breed of domestic cat with Siamese-style point coloration and '
                 'sapphire-blue eyes. The Balinese is also known as the purebred long-haired Siamese since it '
                 'originated as a natural mutation of that breed and hence is essentially the same cat but with a '
                 'medium-length silky coat and a distinctively plumed tail.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/0/05/Old-Style_Balinese_Cat.png',
  'thumbnail_url': 'https://upload.wikimedia.org/wikipedia/commons/0/05/Old-Style_Balinese_Cat.png',
  'image_attribution': 'Photo: Mary Desmond / Wikimedia Commons (CC BY-SA 3.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/balinese/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Balinese_cat',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'birman',
  'common_name': 'Birman',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/birman/',
  'origin': 'Developed in France; foundation stock from Burma (Myanmar)',
  'development': 'The original Birman was crossed with the Siamese and the Persian to create the Birman of today',
  'body_type': 'Cobby',
  'coat_length': 'Semi-long',
  'coat_pattern': 'Mitted colorpoint',
  'description': 'The Birman, also called the "Sacred Cat of Burma", is a domestic cat breed. The Birman is a '
                 'long-haired, colour-pointed cat distinguished by a silky coat, deep blue eyes, and contrasting '
                 'white "gloves" on each paw.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/0/06/Birmanstrofe.jpg',
  'thumbnail_url': 'https://upload.wikimedia.org/wikipedia/commons/0/06/Birmanstrofe.jpg',
  'image_attribution': 'Photo: Kristin Kokkersvold / Wikimedia Commons (Copyrighted free use)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/birman/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Birman',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'bombay',
  'common_name': 'Bombay',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/bombay/',
  'origin': 'United States and Burma (Myanmar)',
  'development': 'Crossbreed between the Black American Shorthair and Sable Burmese',
  'body_type': 'Cobby',
  'coat_length': 'Short',
  'coat_pattern': 'Solid black',
  'description': 'The Bombay cat is a short-haired breed of domestic cat. Bombays are glossy solid black cats with a '
                 'muscular build, and have characteristic large bright copper-golden eyes.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/a/ac/Bombay_femelle.JPG',
  'thumbnail_url': 'https://upload.wikimedia.org/wikipedia/commons/a/ac/Bombay_femelle.JPG',
  'image_attribution': 'Photo: Pititebilette / Wikimedia Commons (CC BY-SA 3.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/bombay/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Bombay_cat',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'burmese',
  'common_name': 'Burmese',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/burmese/',
  'origin': 'Burma (Myanmar)',
  'development': 'Natural',
  'body_type': 'Semi-foreign or semi-cobby',
  'coat_length': 'Short',
  'coat_pattern': 'Solid and Tortoiseshell',
  'description': 'The Burmese cat is a pedigreed breed of domestic cat, originating in Burma, believed to have its '
                 'roots near the Thai–Burma border, and developed by selective breeding in the United States and '
                 'Britain.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/5/5c/British_burmese_-_Andel_Alois_at_Cat_show.JPG',
  'thumbnail_url': 'https://upload.wikimedia.org/wikipedia/commons/5/5c/British_burmese_-_Andel_Alois_at_Cat_show.JPG',
  'image_attribution': 'Photo: Heikkisiltala / Wikimedia Commons (CC BY 3.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/burmese/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Burmese_cat',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'devon-rex',
  'common_name': 'Devon Rex',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/devon-rex/',
  'origin': 'Buckfastleigh, Devon, England, United Kingdom',
  'development': 'Mutation',
  'body_type': 'Semi-foreign',
  'coat_length': 'Rex',
  'coat_pattern': 'All',
  'description': 'The Devon Rex is a tall-eared, short-haired breed of cat that emerged in England during the late '
                 '1950s. The breed is known for its atypical appearance, with an oddly shaped head, large eyes, and '
                 'the short and wavy coat.',
  'image_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/a/ad/Devon_Rex_Cassini.jpeg/1280px-Devon_Rex_Cassini.jpeg',
  'thumbnail_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/a/ad/Devon_Rex_Cassini.jpeg/960px-Devon_Rex_Cassini.jpeg',
  'image_attribution': 'Photo: Anna Belial / Wikimedia Commons (CC BY 4.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/devon-rex/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Devon_Rex',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'egyptian-mau',
  'common_name': 'Egyptian Mau',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/egyptian-mau/',
  'origin': 'Egypt',
  'development': 'Natural',
  'body_type': 'Moderate and muscular',
  'coat_length': 'Short',
  'coat_pattern': 'Spotted tabby',
  'description': 'The Egyptian Mau is a small to medium-sized, short to medium-haired rare standardised cat breed. '
                 'It bears a solid or spotted tabby coat pattern, which makes the Mau relatively unique as it is one '
                 'of the few naturally spotted tabby breeds of domesticated cat.',
  'image_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/72/RoyalNefertt_Serket_of_AchetAton.jpg/1280px-RoyalNefertt_Serket_of_AchetAton.jpg',
  'thumbnail_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/72/RoyalNefertt_Serket_of_AchetAton.jpg/960px-RoyalNefertt_Serket_of_AchetAton.jpg',
  'image_attribution': 'Photo: Achet Aton / Wikimedia Commons (CC BY-SA 4.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/egyptian-mau/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Egyptian_Mau',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'manx',
  'common_name': 'Manx',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/manx/',
  'origin': 'Isle of Man',
  'development': 'Mutation of shortened tail',
  'body_type': 'Moderate',
  'coat_length': 'Short/long',
  'coat_pattern': 'All',
  'description': 'The Manx cat is a breed of domestic cat originating on the Isle of Man, with a mutation that '
                 'shortens the tail. Many Manx have a small stub of a tail, but Manx cats are best known as being '
                 'entirely tailless; this is the most distinguishing characteristic of the breed, along with '
                 'elongated hind legs and a rounded head.',
  'image_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/6/6a/Manx_cat_Latte.jpg/1280px-Manx_cat_Latte.jpg',
  'thumbnail_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/6/6a/Manx_cat_Latte.jpg/960px-Manx_cat_Latte.jpg',
  'image_attribution': 'Photo: Hekl01999 / Wikimedia Commons (CC0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/manx/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Manx_cat',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'norwegian-forest-cat',
  'common_name': 'Norwegian Forest Cat',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/norwegian-forest-cat/',
  'origin': 'Norway',
  'development': 'Natural',
  'body_type': 'Cobby',
  'coat_length': 'Long',
  'coat_pattern': 'All Western',
  'description': 'The Norwegian Forest Cat is a pedigreed breed of domestic cat originating in Northern Europe. This '
                 'landrace breed is adapted to a very cold climate, with a top coat of long, glossy hair and a '
                 'woolly undercoat for insulation.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/6/65/Dalaja-Doll-norv%C3%A9gien-ambre-blotched-tabby_avec-blanc_2008_%28cropped%29.jpg',
  'thumbnail_url': 'https://upload.wikimedia.org/wikipedia/commons/6/65/Dalaja-Doll-norv%C3%A9gien-ambre-blotched-tabby_avec-blanc_2008_%28cropped%29.jpg',
  'image_attribution': 'Photo: Gangburgondes / Wikimedia Commons (CC BY-SA 3.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/norwegian-forest-cat/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Norwegian_Forest_cat',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'russian-blue',
  'common_name': 'Russian Blue',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/russian-blue/',
  'origin': 'Russia',
  'development': 'Natural',
  'body_type': 'Moderate, Oriental',
  'coat_length': 'Short',
  'coat_pattern': 'Solid blue',
  'description': 'The Russian Blue cat, commonly known as the Russian Blue, is a pedigreed cat breed characterised '
                 'by a solid blue coat that has been the breed’s defining feature for over a century. The Russian '
                 'Blue breed is accepted for registry and holds championship status with all major international cat '
                 'registries.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/4/4f/Russian_blue_kitten_%28cropped%29.jpg',
  'thumbnail_url': 'https://upload.wikimedia.org/wikipedia/commons/4/4f/Russian_blue_kitten_%28cropped%29.jpg',
  'image_attribution': 'Photo: Anna Utekhina http://kidsphoto.ru/ / Wikimedia Commons (CC BY-SA 3.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/russian-blue/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Russian_Blue',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'siberian',
  'common_name': 'Siberian',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/siberian/',
  'origin': 'Siberian Tundra, Russia',
  'development': 'Natural',
  'body_type': 'Cobby',
  'coat_length': 'Long',
  'coat_pattern': 'All Western',
  'description': 'The Siberian is a centuries-old landrace of domestic cat in Russia, and recently developed as a '
                 'formal breed with standards promulgated the world over since the late-1980s. Since 2006, the breed '
                 'is recognised for registry and championship status with all major cat registries.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/2/27/Samiha%27s_Siberian_cat_Moon_Pie.jpg',
  'thumbnail_url': 'https://upload.wikimedia.org/wikipedia/commons/2/27/Samiha%27s_Siberian_cat_Moon_Pie.jpg',
  'image_attribution': 'Photo: Floofymarshmallow / Wikimedia Commons (CC BY-SA 4.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/siberian/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Siberian_cat',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'tonkinese',
  'common_name': 'Tonkinese',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/tonkinese/',
  'origin': 'Canada, United States',
  'development': 'Crossbreed between the Burmese and Siamese',
  'body_type': 'Oriental',
  'coat_length': 'Short',
  'coat_pattern': 'Colorpoint, mink, or solid',
  'description': 'Tonkinese is a domestic cat breed produced by crossbreeding between the Siamese and Burmese. '
                 'Members of the breed are distinguished by a pointed coat pattern in a variety of colors.',
  'image_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b7/Tonkinese_Cat_-_Leo.jpg/1280px-Tonkinese_Cat_-_Leo.jpg',
  'thumbnail_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/b/b7/Tonkinese_Cat_-_Leo.jpg/960px-Tonkinese_Cat_-_Leo.jpg',
  'image_attribution': 'Photo: Luigi Leahy / Wikimedia Commons (CC BY-SA 4.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/tonkinese/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Tonkinese_cat',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}},
 {'id': 'turkish-angora',
  'common_name': 'Turkish Angora',
  'scientific_name': 'Felis catus',
  'category': 'domestic_breed',
  'rank': 'breed',
  'parent_id': 'felis-catus',
  'registry': "Cat Fanciers' Association (CFA)",
  'registry_url': 'https://cfa.org/breed/turkish-angora/',
  'origin': 'Turkey',
  'development': 'Natural',
  'body_type': 'Semi-cobby',
  'coat_length': 'Semi-long',
  'coat_pattern': 'All',
  'description': 'The Turkish Angora is a breed of domestic cat. Turkish Angoras are one of the ancient, natural '
                 'breeds of cat, having originated in central Anatolia.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/7/76/Turkish_Angora_in_Ankara_Zoo_%28AO%C3%87%29.JPG',
  'thumbnail_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/76/Turkish_Angora_in_Ankara_Zoo_%28AO%C3%87%29.JPG/960px-Turkish_Angora_in_Ankara_Zoo_%28AO%C3%87%29.JPG',
  'image_attribution': 'Photo: Ankarakediler / Wikimedia Commons (CC BY 3.0)',
  'provenance': {'breed_registry': "Cat Fanciers' Association (CFA)",
                 'registry_url': 'https://cfa.org/breed/turkish-angora/',
                 'registry_verified': '2026-10-25',
                 'descriptive_source': 'https://en.wikipedia.org/wiki/Turkish_Angora',
                 'image_source': 'Wikimedia Commons',
                 'note': 'CFA breed profile fetched and title-checked during curation. Breed names are not '
                         'scientific taxa.'}}]

HYBRIDS = [{'id': 'liger',
  'common_name': 'Liger',
  'scientific_name': 'Panthera leo × Panthera tigris',
  'category': 'hybrid',
  'rank': 'hybrid',
  'parents': ['panthera-leo', 'panthera-tigris'],
  'parent_names': ['Lion (male)', 'Tiger (female)'],
  'description': 'The liger is the hybrid offspring of a male lion and a female tiger. It is not a species or a '
                 'breed and is known only from captivity; males are generally sterile.',
  'note': 'Hybrid cross listed for completeness. Excluded from wild-species, domestic-species, and breed counts.',
  'image_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/71/Liger_couple.jpg/1280px-Liger_couple.jpg',
  'thumbnail_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/7/71/Liger_couple.jpg/960px-Liger_couple.jpg',
  'image_attribution': 'Photo: Hkandy / Wikimedia Commons (CC BY-SA 3.0)',
  'provenance': {'taxonomy': 'Not a taxon; interspecific hybrid',
                 'source': 'https://en.wikipedia.org/wiki/Liger',
                 'image_source': 'Wikimedia Commons'}},
 {'id': 'tigon',
  'common_name': 'Tigon',
  'scientific_name': 'Panthera tigris × Panthera leo',
  'category': 'hybrid',
  'rank': 'hybrid',
  'parents': ['panthera-tigris', 'panthera-leo'],
  'parent_names': ['Tiger (male)', 'Lion (female)'],
  'description': 'The tigon is the hybrid offspring of a male tiger and a female lion. It is not a species or a '
                 'breed and is known only from captivity; males are generally sterile.',
  'note': 'Hybrid cross listed for completeness. Excluded from wild-species, domestic-species, and breed counts.',
  'image_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c2/Tigon_tiger_x_lion_hybrid_by_artbyjrc_df4918k.jpg/1280px-Tigon_tiger_x_lion_hybrid_by_artbyjrc_df4918k.jpg',
  'thumbnail_url': 'https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c2/Tigon_tiger_x_lion_hybrid_by_artbyjrc_df4918k.jpg/960px-Tigon_tiger_x_lion_hybrid_by_artbyjrc_df4918k.jpg',
  'image_attribution': 'Photo: artbyjrc / Wikimedia Commons (CC BY 4.0)',
  'provenance': {'taxonomy': 'Not a taxon; interspecific hybrid',
                 'source': 'https://en.wikipedia.org/wiki/Tigon',
                 'image_source': 'Wikimedia Commons'}},
 {'id': 'leopon',
  'common_name': 'Leopon',
  'scientific_name': 'Panthera pardus × Panthera leo',
  'category': 'hybrid',
  'rank': 'hybrid',
  'parents': ['panthera-pardus', 'panthera-leo'],
  'parent_names': ['Leopard', 'Lion'],
  'description': 'The leopon is a captive-bred hybrid between a leopard and a lion. It is not a species or a breed '
                 'and has no formal taxonomic standing; like most Panthera hybrids, males are generally infertile.',
  'note': 'Hybrid cross listed for completeness. No species account image is available on Wikimedia Commons, so the '
          'image fields are intentionally empty.',
  'image_url': None,
  'thumbnail_url': None,
  'image_attribution': None,
  'provenance': {'taxonomy': 'Not a taxon; interspecific hybrid',
                 'source': 'https://en.wikipedia.org/wiki/Panthera_hybrid',
                 'image_source': None}},
 {'id': 'pumapard',
  'common_name': 'Pumapard',
  'scientific_name': 'Puma concolor × Panthera pardus',
  'category': 'hybrid',
  'rank': 'hybrid',
  'parents': ['puma-concolor', 'panthera-pardus'],
  'parent_names': ['Cougar', 'Leopard'],
  'description': 'The pumapard is a hybrid of a cougar and a leopard, recorded from both reciprocal pairings in '
                 'captivity. It is not a species or a breed and typically shows dwarfism.',
  'note': 'Hybrid cross listed for completeness. Excluded from wild-species, domestic-species, and breed counts.',
  'image_url': 'https://upload.wikimedia.org/wikipedia/commons/c/c2/Pumapard-1904.jpg',
  'thumbnail_url': 'https://upload.wikimedia.org/wikipedia/commons/c/c2/Pumapard-1904.jpg',
  'image_attribution': 'Wikimedia Commons (Public domain)',
  'provenance': {'taxonomy': 'Not a taxon; interspecific hybrid',
                 'source': 'https://en.wikipedia.org/wiki/Pumapard',
                 'image_source': 'Wikimedia Commons'}}]

# --- END CATALOG ADDITIONS ---

CATEGORY_WILD = "wild_species"
CATEGORY_DOMESTIC = "domestic_species"
CATEGORY_BREED = "domestic_breed"
CATEGORY_HYBRID = "hybrid"


def _enrich_species(item):
    record = dict(item)
    is_domestic = record["id"] == "felis-catus"
    record["category"] = CATEGORY_DOMESTIC if is_domestic else CATEGORY_WILD
    record["rank"] = "species"
    record["parent_id"] = None
    record["taxonomy_source"] = "IUCN/SSC Cat Specialist Group (Kitchener et al. 2017)"
    resolved = _resolved_taxon_ids().get(record["id"])
    if resolved:
        record["inaturalist_taxon_id"] = resolved["inaturalist_taxon_id"]
        record["gbif_taxon_key"] = resolved["gbif_taxon_key"]
    record.setdefault(
        "provenance",
        {
            "taxonomy": "IUCN/SSC Cat Specialist Group (Kitchener et al. 2017)",
            "image_source": "Wikimedia Commons",
            "species_account": "Curated record in backend/scripts/build_catalog.py",
        },
    )
    return record


def _validate(species, breeds, hybrids):
    records = species + breeds + hybrids
    ids = [record["id"] for record in records]
    duplicates = sorted({item for item in ids if ids.count(item) > 1})
    assert not duplicates, f"duplicate catalog ids: {duplicates}"

    wild = [item for item in species if item["category"] == CATEGORY_WILD]
    domestic = [item for item in species if item["category"] == CATEGORY_DOMESTIC]
    assert len(wild) == 40, f"expected 40 wild species, found {len(wild)}"
    assert len(domestic) == 1, f"expected 1 domestic species, found {len(domestic)}"
    assert domestic[0]["id"] == "felis-catus", "domestic species must be felis-catus"
    assert all(item["is_wild"] is True for item in wild), "wild species must set is_wild=True"
    assert all(item["is_wild"] is False for item in domestic), "domestic species must set is_wild=False"

    species_ids = {item["id"] for item in species}
    for breed in breeds:
        assert breed["category"] == CATEGORY_BREED, f"{breed['id']}: wrong category"
        assert breed["rank"] == "breed", f"{breed['id']}: wrong rank"
        assert breed["parent_id"] == "felis-catus", f"{breed['id']}: breed parent must be felis-catus"
        assert breed["registry_url"], f"{breed['id']}: missing registry URL"
        assert breed["image_url"], f"{breed['id']}: missing image"
    for hybrid in hybrids:
        assert hybrid["category"] == CATEGORY_HYBRID, f"{hybrid['id']}: wrong category"
        assert hybrid["rank"] == "hybrid", f"{hybrid['id']}: wrong rank"
        assert set(hybrid["parents"]).issubset(species_ids), f"{hybrid['id']}: unknown parent"
    for item in species:
        assert item["image_url"], f"{item['id']}: missing image"
        assert item["provenance"], f"{item['id']}: missing provenance"
        assert item.get("inaturalist_taxon_id"), f"{item['id']}: missing iNaturalist taxon id"
        assert item.get("gbif_taxon_key"), f"{item['id']}: missing GBIF taxon key"

    resolved = _resolved_taxon_ids()
    assert set(resolved) == species_ids, "taxon_ids.json is out of sync with the species list"
    inat_ids = [item["inaturalist_taxon_id"] for item in species]
    gbif_keys = [item["gbif_taxon_key"] for item in species]
    assert len(set(inat_ids)) == len(inat_ids), "duplicate iNaturalist taxon ids"
    assert len(set(gbif_keys)) == len(gbif_keys), "duplicate GBIF taxon keys"

    return wild, domestic


def build():
    species = [_enrich_species(item) for item in SPECIES + NEW_SPECIES]
    breeds = [dict(item) for item in BREEDS]
    hybrids = [dict(item) for item in HYBRIDS]
    wild, domestic = _validate(species, breeds, hybrids)

    taxonomy = dict(TAXONOMY)
    taxonomy.update(
        wild_species_count=len(wild),
        domestic_species_count=len(domestic),
        species_count=len(species),
        breed_count=len(breeds),
        hybrid_count=len(hybrids),
        lineage_count=len({item["lineage"] for item in species}),
    )

    output_path = Path("backend/app/data/species_catalog.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(
            {"taxonomy": taxonomy, "species": species, "breeds": breeds, "hybrids": hybrids},
            f,
            indent=2,
            ensure_ascii=False,
        )
    print(
        "Successfully generated "
        f"{len(wild)} wild species, {len(domestic)} domestic species, "
        f"{len(breeds)} breeds, and {len(hybrids)} hybrids to {output_path}"
    )

if __name__ == "__main__":
    build()
