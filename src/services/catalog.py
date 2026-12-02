class CatalogService:
    def __init__(self, uow, repo_name, model, schema):
        self.uow = uow
        self.repo_name = repo_name
        self.model = model
        self.schema = schema

    def save(self, data, item_id=None):
        with self.uow as u:
            repo = getattr(u, self.repo_name)
            if item_id is None:
                item = self.model(**data.model_dump())
                repo.add(item)
            else:
                item = repo.require(item_id)
                for key, value in data.model_dump().items():
                    setattr(item, key, value)
            u.session.flush()
            return self.schema.model_validate(item)

    def get(self, item_id):
        with self.uow as u:
            return self.schema.model_validate(getattr(u, self.repo_name).require(item_id))

    def delete(self, item_id):
        with self.uow as u:
            getattr(u, self.repo_name).delete(item_id)
