"""Preparation only: no theme mutation, file replacement or metafieldsSet."""
DEFINITIONS = '''query HeroDefinitions($after: String) {
 metafieldDefinitions(first: 30, after: $after, ownerType: SHOP, namespace: "tlc_hero") {
  nodes { id key type { name } access { storefront } validations { name value } }
  pageInfo { hasNextPage endCursor }
 }
 shop { id myshopifyDomain }
}'''
CREATE_DEFINITION = '''mutation HeroDefinitionCreate($definition: MetafieldDefinitionInput!) {
 metafieldDefinitionCreate(definition: $definition) {
  createdDefinition { id key } userErrors { field message }
 }
}'''
STAGE = '''mutation HeroStage($input: [StagedUploadInput!]!) {
 stagedUploadsCreate(input: $input) {
  stagedTargets { url resourceUrl parameters { name value } } userErrors { field message }
 }
}'''
CREATE_FILE = '''mutation HeroFileCreate($files: [FileCreateInput!]!) {
 fileCreate(files: $files) {
  files { id fileStatus ... on MediaImage { image { url width height } } }
  userErrors { field message }
 }
}'''
READ_FILE = '''query HeroFileRead($id: ID!) {
 node(id: $id) { ... on MediaImage { id fileStatus image { url width height } } }
}'''
FIND_FILE = '''query HeroFileFind($query: String!) {
 files(first: 2, query: $query) {
  nodes { id fileStatus ... on MediaImage { image { url width height } } }
  pageInfo { hasNextPage }
 }
}'''
READ_QUERIES = frozenset((DEFINITIONS, READ_FILE, FIND_FILE))
WRITE_QUERIES = frozenset((CREATE_DEFINITION, STAGE, CREATE_FILE))
