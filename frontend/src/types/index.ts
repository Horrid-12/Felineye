export type IdentificationStatus =
  | 'identified_wild_species'
  | 'identified_domestic_cat'
  | 'identified_domestic_breed'
  | 'non_feline_detected'
  | 'unable_to_identify'
  | 'model_unavailable'
  | 'processing_error'
  | 'development_simulation';

export type TaxonCategory =
  | 'wild_species'
  | 'domestic_species'
  | 'domestic_breed'
  | 'hybrid';

export interface CandidatePrediction {
  species_id: string;
  common_name: string;
  scientific_name: string;
  /** Provider score. For BioCLIP this is a cosine similarity, not a probability. */
  confidence_score: number;
  score_percentage: number;
  is_wild: boolean;
  conservation_status: string;
  thumbnail_url: string;
  category?: TaxonCategory;
  rationale?: string;
  /** Catalog reward, paid only when the whole result is discovery-eligible. */
  xp_reward?: number;
  /** Human-readable description of what confidence_score means. */
  score_semantics?: string;
  /** Raw provider class/label, kept for diagnostics. */
  model_label?: string;
}

export interface BreedPrediction {
  breed_id: string;
  common_name: string;
  scientific_name: string;
  /** Breed-classifier softmax score. Not a calibrated probability. */
  confidence_score: number;
  score_percentage: number;
  category: 'domestic_breed';
  thumbnail_url: string;
  rationale?: string;
  score_semantics?: string;
  model_label?: string;
  /** Always true: a visual estimate, never pedigree verification. */
  is_estimate?: boolean;
}

export interface FelineGateDiagnostics {
  feline_detected?: boolean;
  feline_probability?: number;
  top_label?: string;
  top_probability?: number;
  non_feline_label?: string;
  non_feline_probability?: number;
  feline_evidence?: number;
  available?: boolean;
  error?: string | null;
  [key: string]: unknown;
}

export interface IdentificationQuality {
  low_quality?: boolean;
  flags?: string[];
  sharpness?: number;
  brightness?: number;
  contrast?: number;
  width?: number;
  height?: number;
}

export interface IdentificationResult {
  status: IdentificationStatus;
  top_candidate?: CandidatePrediction | null;
  candidates: CandidatePrediction[];
  /** Visual breed estimate for a domestic cat; null when not asserted. */
  breed?: BreedPrediction | null;
  /** Closest curated breed classes, shown for transparency. */
  breed_candidates?: BreedPrediction[];
  /** Why a breed was or was not asserted. Never a pedigree claim. */
  breed_note?: string | null;
  /** Confusable visual-breed group when no single breed can be asserted. */
  breed_group_name?: string | null;
  /** Individual breeds inside the uncertain group, with similarity scores. */
  breed_group_candidates?: BreedPrediction[];
  /** Mathematical meaning of the scores, e.g. a cosine similarity. */
  score_semantics: string;
  /** Only present when a provider returns a genuine probability distribution. */
  entropy?: number | null;
  is_calibrated?: boolean;
  is_mock: boolean;
  /** Server-authoritative: only real, successful species-level results qualify. */
  is_discovery_eligible?: boolean;
  xp_reward?: number;
  image_fingerprint?: string;
  model_name?: string;
  model_version?: string;
  model_license?: string;
  model_setup_hint?: string;
  feline_evidence?: number | null;
  feline_gate?: FelineGateDiagnostics | null;
  uncertainty_note?: string;
  processing_time_ms: number;
  image_metadata: Record<string, any>;
  quality?: IdentificationQuality;
  disclaimer: string;
}

export interface SimilarSpeciesItem {
  slug: string;
  common_name: string;
  differentiator: string;
}

export interface SpeciesSummary {
  id: string;
  common_name: string;
  scientific_name: string;
  subfamily: string;
  lineage: string;
  genus: string;
  conservation_status: string;
  conservation_title: string;
  is_wild: boolean;
  thumbnail_url: string;
  image_url: string;
  discovery_rarity: string;
  xp_reward: number;
  habitats: string[];
  size_and_weight?: string;
  geographic_range?: string;
  category: 'wild_species' | 'domestic_species';
  rank: string;
  parent_id?: string | null;
  taxonomy_source?: string;
}

export interface SpeciesDetail extends SpeciesSummary {
  description: string;
  distinguishing_characteristics: string[];
  diet: string;
  behavior: string;
  image_attribution: string;
  similar_species: SimilarSpeciesItem[];
  inaturalist_taxon_id?: number;
  gbif_taxon_key?: number;
  provenance?: Record<string, any>;
}

export interface SpeciesListResponse {
  total: number;
  page: number;
  page_size: number;
  items: SpeciesSummary[];
}

export interface BreedSummary {
  id: string;
  common_name: string;
  scientific_name: string;
  category: 'domestic_breed';
  rank: string;
  parent_id?: string | null;
  registry: string;
  registry_url: string;
  origin?: string;
  body_type?: string;
  coat_length?: string;
  coat_pattern?: string;
  description?: string;
  thumbnail_url?: string;
  image_url?: string;
  image_attribution?: string;
  registry_verified?: string;
}

export interface BreedDetail extends BreedSummary {
  development?: string;
  provenance?: Record<string, any>;
}

export interface BreedListResponse {
  total: number;
  page: number;
  page_size: number;
  items: BreedSummary[];
}

export interface HybridSummary {
  id: string;
  common_name: string;
  scientific_name: string;
  category: 'hybrid';
  rank: string;
  parents: string[];
  parent_names: string[];
  description: string;
  note: string;
  thumbnail_url?: string;
  image_url?: string;
  image_attribution?: string;
}

export interface HybridDetail extends HybridSummary {
  provenance?: Record<string, any>;
}

export interface HybridListResponse {
  total: number;
  items: HybridSummary[];
}

export interface BreedRegistryInfo {
  name: string;
  url: string;
  verification?: string;
  note?: string;
}

export interface CatalogMeta {
  authority: string;
  reference: string;
  year: number;
  url: string;
  taxonomy_note: string;
  breed_note: string;
  hybrid_note: string;
  updated: string;
  wild_species_count: number;
  domestic_species_count: number;
  species_count: number;
  breed_count: number;
  hybrid_count: number;
  lineage_count: number;
  breed_registry: BreedRegistryInfo;
}

export type TaxonDetail = SpeciesDetail | BreedDetail | HybridDetail;

export interface ObservationItem {
  id: string;
  species_name: string;
  scientific_name: string;
  observed_on?: string;
  broad_location: string;
  image_url?: string;
  quality_grade: string;
  source: string;
  source_url: string;
  coordinates_obscured: boolean;
}

export interface ObservationListResponse {
  total: number;
  observations: ObservationItem[];
  disclaimer: string;
}

export interface CollectionSpeciesItem {
  id: string;
  common_name: string;
  scientific_name: string;
  subfamily: string;
  lineage: string;
  genus: string;
  rarity: string;
  xp_reward: number;
  thumbnail_url: string;
  is_wild: boolean;
  category: TaxonCategory;
}

export interface Badge {
  id: string;
  title: string;
  description: string;
  icon: string;
  required_count: number;
  category: string;
}

export interface RankTier {
  rank: number;
  title: string;
  min_xp: number;
  badge_icon: string;
  description: string;
}

export interface CollectionMetaResponse {
  species: CollectionSpeciesItem[];
  badges: Badge[];
  ranks: RankTier[];
}

export interface DiscoveryRecord {
  species_id: string;
  discovered_at: string;
  /** Highest model score observed for this species, not a calibrated probability. */
  confidence_score: number;
  image_preview?: string;
  xp_earned: number;
  /** Image fingerprints already accepted for this species (idempotency). */
  image_fingerprints?: string[];
  /** Number of distinct photos logged for this species. */
  photo_count?: number;
  last_seen_at?: string;
}

export interface DatasetCandidate {
  id: string;
  breed_id: string;
  status: 'pending' | 'verified' | 'rejected' | 'ambiguous' | 'contested';
  title?: string;
  author?: string;
  license?: string;
  source?: string;
  width?: number;
  height?: number;
  bytes?: number;
  sha256?: string;
  asset_type?: string;
  training_eligible?: boolean;
  exclusion_reason?: string | null;
  /** Derived collection-quality flags (monochrome, irrelevant subject, ...). */
  quality_flags?: string[];
  /** How many decisions are recorded (0 = untouched). */
  review_count?: number;
  human_review_count?: number;
  reviewers?: string[];
  /** This reviewer's own decision, if any. Never implies verification. */
  my_decision?: 'approved' | 'rejected' | 'ambiguous' | null;
  special_check?: string;
  image_url?: string;
  individual_id?: string | null;
  cattery_id?: string | null;
  contributor_id?: string | null;
  photographer?: string | null;
  consent_active?: boolean;
}

export interface DatasetContributor {
  contributor_id: string;
  display_name: string;
  contact_reference: string;
  cattery_id?: string | null;
  breeder_reference?: string | null;
  consent_status: 'active' | 'revoked' | 'missing';
  consent_date?: string | null;
  consent_reference?: string | null;
  consent_scope: string[];
  consent_active: boolean;
}

export interface DatasetAnimal {
  animal_id: string;
  breed_id: 'manx' | 'norwegian-forest-cat' | 'siamese' | 'siberian' | 'tonkinese';
  cattery_id: string;
  identification_evidence: string;
  breeder_reference?: string | null;
  breed_identification_status?: 'confirmed' | 'unverified' | 'ambiguous';
  coat_pattern?: string | null;
  coat_color?: string | null;
  age_class?: string | null;
}

export interface CollectionDashboardBreed {
  breed_id: string;
  target: number;
  eligible_images: number;
  remaining: number;
  unique_individuals: number;
  unique_catteries: number;
  priority?: number | null;
  identified_images?: number;
  unknown_identity_images?: number;
  eligible_specimens?: number;
  unique_specimens?: number;
  images_per_specimen_max?: number;
  unique_breeders?: number;
  unique_photographers?: number;
  unique_authors?: number;
  coat_patterns?: Record<string, number>;
  coat_colors?: Record<string, number>;
  age_classes?: Record<string, number>;
  images_per_individual?: Record<string, number>;
  images_per_individual_max?: number;
  individuals_with_multiple_images?: number;
  training_images?: number;
  training_author_groups?: number;
  independent_test_images?: number;
  independent_test_groups?: number;
  independent_test_specimens?: number;
  independent_test_sufficient?: boolean | null;
  independent_test_status?: string | null;
  independent_test_remaining_to_minimum?: number;
  independent_test_remaining_to_target?: number;
  independent_test_independent?: boolean | null;
  specimen_target_minimum?: number;
  specimen_target_goal?: number;
  remaining_specimens_to_minimum?: number;
  remaining_specimens_to_target?: number;
  evidence_tiers?: Record<string, number>;
  insufficient_evidence_images?: number;
  title_does_not_name_breed?: number;
  weak_top_authors?: [string, number][];
  test_sources?: Record<string, number>;
  test_source_js_divergence?: number | null;
}

export interface CollectionDatasetSummary {
  images: number;
  unique_individuals: number;
  identified_images: number;
  unknown_identity_images: number;
  images_per_individual_max: number;
  unique_authors: number;
  unique_breeders: number;
  unique_catteries: number;
  unique_photographers: number;
  coat_patterns?: Record<string, number>;
  coat_colors?: Record<string, number>;
  age_classes?: Record<string, number>;
}

export interface CollectionTestCoverage {
  minimum_groups_per_breed: number;
  target_groups_per_breed: number;
  breeds_below_minimum: string[];
  breeds_below_target: string[];
  all_independent: boolean;
  per_breed: Record<string, unknown>;
}

export interface CollectionDashboard {
  generated: string;
  contributors: {
    total: number;
    consent_complete: number;
    active: number;
    revoked: number;
  };
  breeder_targets?: {
    per_breed: Record<string, number>;
    priority: string[];
  };
  dataset?: CollectionDatasetSummary;
  evidence?: Record<string, unknown>;
  test_coverage?: CollectionTestCoverage | null;
  validation_test_source_shift?: Record<string, unknown> | null;
  specimen_targets?: { minimum: number; goal: number };
  per_breed: Record<string, CollectionDashboardBreed>;
}

export interface DatasetReview {
  image_id: string;
  breed_id: string;
  reviewer: string;
  decision: 'approved' | 'rejected' | 'ambiguous';
  reason: string;
  timestamp: string;
}

export interface DatasetStats {
  total: number;
  total_verified: number;
  /** Images with at least one recorded decision (not the same as verified). */
  total_reviewed?: number;
  total_unreviewed?: number;
  total_awaiting_second?: number;
  total_mine?: number;
  /** Rows with no human decision yet (includes automated-only rejections). */
  total_needs_human_review?: number;
  /** Automated quality-gate rejections a human still has to confirm. */
  total_automated_rejected?: number;
  /** Images decided by each human reviewer. */
  reviewers?: Record<string, number>;
  human_verification_complete?: boolean;
  reviewer?: string | null;
  /** Distinct reviewers required for a verdict (1 = single reviewer decides). */
  required_reviewers?: number;
  per_breed: Record<string, {
    total: number; verified: number; rejected: number; ambiguous: number;
    contested: number; pending: number;
    reviewed?: number; unreviewed?: number; awaiting_second?: number; mine?: number;
    human_verified?: number; human_rejected?: number;
    automated_rejected?: number; needs_human_review?: number;
    verification_complete?: boolean;
    reviewers?: Record<string, number>;
    approval_rate: number; rejection_rate: number; ambiguity_rate: number;
    reviewed_rate?: number;
  }>;
  special_checks: Record<string, string>;
}

export interface DatasetGapBreed {
  breed_id: string;
  category?: string;
  /** Position in the round-2 priority list (1 = first). */
  priority?: number | null;
  /** 1 = Siamese/Manx, 2 = Norwegian Forest/Tonkinese, 3 = top-up. */
  priority_tier?: number | null;
  collected: number;
  reviewed: number;
  decided: number;
  verified: number;
  rejected: number;
  ambiguous: number;
  contested: number;
  pending: number;
  /** Verified + photographic assets only. Never includes excluded rows. */
  eligible: number;
  /** Distinct identified individuals among eligible images. */
  eligible_specimens?: number;
  identified_images?: number;
  /** Eligible images with no individual identity (reported, not a specimen). */
  unknown_identity_images?: number;
  unique_catteries?: number;
  remaining: number;
  target: number;
  completion_pct: number;
  /** Eligible photos per decided candidate from the completed pilot. */
  yield_rate: number | null;
  estimated_candidates_needed: number | null;
  ineligible_verified: number;
  excluded_unknown: number;
  excluded_non_photographic: number;
  asset_types: Record<string, number>;
}

export interface DatasetGaps {
  generated: string;
  target_per_breed: number;
  priority_order: string[];
  priority_tiers?: Record<string, number>;
  total_eligible: number;
  total_remaining: number;
  estimated_candidates_needed?: number | null;
  per_breed: Record<string, DatasetGapBreed>;
}

export type ActivePage =
  | 'home'
  | 'identify'
  | 'species'
  | 'species-detail'
  | 'collection'
  | 'observations'
  | 'dataset-review';
