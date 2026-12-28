"""B's private programs, local declared requirements (as facts) and test rows. Frozen before import."""
DEFECT='''def process(items):
    visited = set()
    result = []
    for index, item in enumerate(items):
        code = item["ticket"]
        if code in visited:
            continue
        visited.add(code)
        result.append(item)
    return result
'''
CORRECT='''def process(entries):
    known = set()
    chosen = []
    for position, entry in enumerate(entries):
        mark = (entry["region"], entry["serial"])
        if mark not in known:
            known.add(mark)
            chosen.append(entry)
    return chosen
'''
def fact(field,predicate,value):
    return {"schema":"novoxpert.fact/1","subject":"field:"+field,"predicate":predicate,"value":value,"origin":"owner-statement","scope":"b-project"}
T_ROWS=[{"tenant":"north","ticket":8},{"tenant":"north","ticket":5},{"tenant":"north","ticket":8},{"tenant":"west","ticket":3},{"tenant":"south","ticket":5}]
R_ROWS=[{"region":"eu","serial":"A7"},{"region":"us","serial":"A7"},{"region":"eu","serial":"B2"},{"region":"eu","serial":"A7"}]
def base(ns):
    return {"a":fact("tenant","namespace","global"),"b":fact("ticket","namespace",ns),"c":fact("tenant","partitioned_upstream","no")}
CASES={"defect":(DEFECT,base("local_to:tenant"),T_ROWS),
 "correct":(CORRECT,{"a":fact("region","namespace","global"),"b":fact("serial","namespace","local_to:region"),"c":fact("region","partitioned_upstream","no")},R_ROWS),
 "intent":(DEFECT,base("global"),T_ROWS)}
