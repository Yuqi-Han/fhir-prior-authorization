"""Generate fictional source and target records. No patient or payer file inputs."""
from datetime import date,timedelta
from random import Random
from rules import SERVICES


def context(i):
    rng=Random(73*i)
    return (f'PA-{i:04}',rng.choice(SERVICES),rng.choice(['North','Lake','Bay','Hill']),
            rng.choice(['PPO','HMO']),(date(2026,1,1)+timedelta(days=rng.randrange(181))).isoformat())


def scenario(i):
    if i==92:
        return [[3],[3],[]]
    if i==55:
        return [[5,8],[8],[]]
    if i==17:
        return [[9],[],[9]]
    if i==20:
        return [[8],[8],[8]]
    r=Random(853*i)
    if r.random()<0.53:
        return [[],[],[10] if r.random()<0.04 else []]
    first=[r.choice([x for x in range(1,31) if x!=26]+[8,8,8,3,3,14])]
    if r.random()<0.43:
        first.append(r.choice([5,8,10,11,14,21]))
    middle=r.choice([[],[],first,first[:1],[26]])
    last=r.choice([[],[],[],first[:1],middle,[26],[25],[27],[9]])
    return [first,middle,last]


def make(i,revision,defects):
    key,service,provider,plan,day=context(i)
    base='https://example.invalid/fhir/'
    resources=[]
    def add(kind,identifier=key,**attrs):
        item=dict(resourceType=kind,id=identifier,**attrs)
        resources.append(item)
        return item
    def ref(kind,identifier=key):
        return dict(reference=kind+'/'+identifier)
    def code(kind,value):
        return dict(coding=[dict(system='http://terminology.hl7.org/CodeSystem/'+kind,code=value)])
    pt=ref('Patient')
    other=ref('Patient','other')
    add('Patient',active=True)
    add('Practitioner',active=True)
    add('Organization',provider,name=provider)
    add('Organization',plan,name=plan)
    coverage=add('Coverage',status='active',beneficiary=pt,payor=[ref('Organization',plan)],
                 period=dict(start='2026-01-01',end='2026-12-31'))
    order=add('ServiceRequest',status='active',intent='order',subject=pt,requester=ref('Practitioner'),code=dict(text=service))
    condition=add('Condition',subject=pt,code=dict(text='Synthetic indication'))
    form=add('Questionnaire',status='active',url=base+'form/'+service,
             item=[dict(linkId='ready',type='boolean',text='Evidence checklist complete?')])
    qr=add('QuestionnaireResponse',status='completed',subject=pt,questionnaire=form['url'],
           item=[dict(linkId='ready',answer=[dict(valueBoolean=True)])])
    doc=add('DocumentReference',status='current',subject=pt,date=day+'T00:00:00Z',
            content=[dict(attachment=dict(url=base+'mock/'+key))])
    expected=[service]*(1+int(i%7==0 or 16 in defects))
    claim=add('Claim',status='active',use='preauthorization',type=code('claim-type','professional'),
              patient=pt,created=day,provider=ref('Organization',provider),priority=code('processpriority','normal'),
              insurance=[dict(sequence=1,focal=True,coverage=ref('Coverage'))],
              referral=ref('ServiceRequest'),diagnosis=[dict(sequence=1,diagnosisReference=ref('Condition'))],
              supportingInfo=[dict(sequence=1,category=dict(text='Evidence'),valueReference=ref('DocumentReference'))],
              item=[dict(sequence=j+1,productOrService=dict(text=v),servicedDate=day) for j,v in enumerate(expected)])
    response=add('ClaimResponse',status='active',type=claim['type'],use='preauthorization',patient=pt,
                 created=day,insurer=ref('Organization',plan),request=ref('Claim'),outcome='queued')
    for n in defects:
        if n==1: resources.append(doc)
        if n==2: claim['use']='claim'
        if n==3: claim['patient']=other
        if n==4: claim['insurance'][0]['coverage']={}
        if n==5: coverage['beneficiary']=other
        if n==6: coverage['status']='cancelled'
        if n==7: coverage['period']['end']='2025-12-31';coverage['period']['start']='2025-01-01'
        if n==8: claim.pop('supportingInfo',None)
        if n==9: doc['subject']=other
        if n==10: claim['provider']={}
        if n==11: coverage.pop('status',None)
        if n==12: coverage.pop('period',None)
        if n==13: coverage['period']['start']='invalid'
        if n==14: doc['content']=[]
        if n==15: claim['item'][0].pop('servicedDate',None)
        if n==16: claim['item'][1]['sequence']=1
        if n==17: claim['item'][0]['productOrService']['text']='Unknown'
        if n==18: order['requester']={}
        if n==19: order['subject']=other
        if n==20: condition['subject']=other
        if n==21: qr['item']=[]
        if n==22: qr['questionnaire']=base+'archived'
        if n==23: response['request']={}
        if n==24: claim['status']='draft'
        if n==28: claim['item']=[]
        if n==29: doc['date']='2025-01-01T00:00:00Z'
        if n==30: claim['item'][0]['productOrService']['text']=SERVICES[(SERVICES.index(service)+1)%3]
    b=dict(resourceType='Bundle',id=key,type='collection',entry=[
        dict(fullUrl=base+r['resourceType']+'/'+r['id'],resource=r) for r in resources])
    return b,expected,0 if 26 in defects else 2 if 27 in defects else 1,30 if 25 in defects else 0
