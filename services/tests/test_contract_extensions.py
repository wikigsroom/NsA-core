from jsonschema import Draft202012Validator
from catalog.contracts import OPENAPI, DOCUMENTS


def test_merged_api_has_unique_operations_and_explicit_role_and_mutation_guards():
    operations = []
    for path, methods in OPENAPI['paths'].items():
        for method, operation in methods.items():
            if method not in {'get', 'post', 'put', 'patch', 'delete'}: continue
            operations.append(operation['operationId'])
            if path.startswith('/admin/'):
                assert operation['security'] == [{'adminBearer': []}]
                assert operation['x-allowed-roles']
            if method != 'get': assert {'$ref': '#/components/parameters/IdempotencyKey'} in operation['parameters']
    assert len(operations) == len(set(operations))
    assert {'getOperatorIdentity', 'setPrincipalRoles', 'getSubjectRoles', 'changeSubjectRoles', 'getDiagnosticAccess', 'revokeSigningKey'}.issubset(operations)
    for schema in DOCUMENTS.values(): Draft202012Validator.check_schema(schema)
