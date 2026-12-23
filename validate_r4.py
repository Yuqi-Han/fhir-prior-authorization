"""Offline structural check using an official R4 schema ZIP supplied by the caller."""
import sys, zipfile, json
from jsonschema import Draft6Validator
from fixtures import make

schema=json.loads(zipfile.ZipFile(sys.argv[1]).read('fhir.schema.json'))
def validate(b):
    for r in [b]+[x['resource'] for x in b['entry']]:
        v=Draft6Validator({'definitions':schema['definitions'],'$ref':'#/definitions/'+r['resourceType']})
        for e in v.iter_errors(r):
            print(r['resourceType'],e.json_path,e.message[:150])
            return False
    return True

if __name__=='__main__':
    for i in [1,7,55]:
        assert validate(make(i,1,[])[0])
    assert not validate(make(1,1,[13])[0])
    print('PASS: 3 clean collections and one expected rejection. R4 JSON structure only.')
