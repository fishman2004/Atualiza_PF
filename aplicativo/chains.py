"""Dependências do catálogo. Validação antes de alterar o banco ou iniciar a fila."""
def plan(files, roots, overrides=None):
    by_id={f['id']:f for f in files}
    result=[]
    visiting=set()
    complete=set()
    def visit(key):
        if key not in by_id:
            raise ValueError('Uma das planilhas de origem não está cadastrada.')
        if key in visiting:
            raise ValueError('Essa ordem criaria um ciclo em '+by_id[key]['name']+'. Remova o vínculo circular.')
        if key in complete:
            return
        visiting.add(key)
        for parent in (overrides or {}).get(key,by_id[key]['requires']):
            visit(parent)
        visiting.remove(key)
        result.append(key)
        complete.add(key)
    for key in roots:
        visit(key)
    return result


def dependents(queue,key):
    affected={key}
    while True:
        before=len(affected)
        affected.update(j['id'] for j in queue if affected.intersection(j['waiting']))
        if before==len(affected):
            return affected-{key}
