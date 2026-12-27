"""The only remote target is an existing tlc_hero/preview entry."""
CHECK = '''query HeroPreviewCheck {
  shop { id primaryDomain { host } }
  metaobjectByHandle(handle: {type:"tlc_hero", handle:"preview"}) {
    id type handle updatedAt fields { key value }
    definition { id access { storefront } fieldDefinitions { key type { name } } }
  }
  themes(first: 6, roles: [MAIN, UNPUBLISHED]) {
    pageInfo { hasNextPage }
    nodes {
      id name role
      files(first:1, filenames:["templates/index.json"]) {
        nodes { filename body { ... on OnlineStoreThemeFileBodyText { content } } }
      }
    }
  }
}'''
UPDATE = '''mutation HeroPreviewUpdate($id: ID!, $input: MetaobjectUpdateInput!) {
  metaobjectUpdate(id:$id, metaobject:$input) {
    metaobject { id }
    userErrors { field message }
  }
}'''
