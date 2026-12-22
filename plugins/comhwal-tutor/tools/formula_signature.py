"""Bounded structural equivalence for the tutor's original Excel rubrics.

No formula calculation, names, external references, arrays, union/intersection,
or algebraic simplification. Preserve literal text, anchors, operand order and
function choice except explicit, narrow function-specific equivalences.
"""
import re

MAX_LENGTH = 2048
MAX_TOKENS = 256
MAX_DEPTH = 32
MAX_EXPANDED_REFS = 64

REF = r"\$?[A-Za-z]{1,3}\$?[1-9][0-9]{0,6}"
TOKEN = re.compile(
    rf'(?P<string>"(?:[^"\r\n]|"")*")|'
    rf'(?P<range>{REF}:{REF})(?![A-Za-z0-9_.$])|'
    rf'(?P<ref>{REF})(?![A-Za-z0-9_.$])|'
    r'(?P<number>[0-9]{1,15}(?:\.[0-9]{1,15})?)(?![A-Za-z0-9_.])|'
    r'(?P<name>[A-Za-z_][A-Za-z0-9_.]*)|'
    r'(?P<op><=|>=|<>|[=<>+*/&(),-])|(?P<space> +)',
    re.ASCII,
)
REF_PARTS = re.compile(r"(\$?)([A-Z]{1,3})(\$?)([1-9][0-9]{0,6})", re.ASCII)
FUNCTIONS = {
    "SUM": None, "AVERAGE": None, "MAX": None, "COUNTIF": (2,),
    "SUMIF": (2,3), "IF": (3,), "VLOOKUP": (4,), "INDEX": (2,),
    "MATCH": (3,), "LEFT": (2,), "DATE": (3,), "IFERROR": (2,),
    "COUNTIFS": (4,), "SUMIFS": (5,), "RANK.EQ": (2,3), "_XLFN.RANK.EQ": (2,3),
    "ROUND": (2,), "ROUNDUP": (2,), "ROUNDDOWN": (2,), "INT": (1,), "MOD": (2,),
    "RIGHT": (2,), "MID": (3,), "LEN": (1,), "AND": (2,), "OR": (2,),
    "COUNT": None, "COUNTA": None, "MIN": None, "LARGE": (2,), "SMALL": (2,),
    "AVERAGEIF": (3,), "SUMPRODUCT": (2,), "HLOOKUP": (4,), "YEAR": (1,), "MONTH": (1,),
    "DAY": (1,), "WEEKDAY": (2,), "TEXT": (2,), "FIND": (2,), "SEARCH": (2,),
    "DSUM": (3,), "DCOUNT": (3,), "SUBSTITUTE": (3,),
    "AVERAGEIFS": (5,), "DAVERAGE": (3,), "DMAX": (3,), "DMIN": (3,), "DCOUNTA": (3,),
    "CHOOSE": (4,), "DAYS": (2,), "_XLFN.DAYS": (2,), "EDATE": (2,), "EOMONTH": (2,),
    "XLOOKUP": (4,5,6), "_XLFN.XLOOKUP": (4,5,6), "XMATCH": (2,3,4), "_XLFN.XMATCH": (2,3,4),
    "ISNUMBER": (1,), "PMT": (3,4,5),
    "MEDIAN": (1,), "MODE.SNGL": (1,), "STDEV.S": (1,), "VAR.S": (1,),
    "_XLFN.MODE.SNGL": (1,), "_XLFN.STDEV.S": (1,), "_XLFN.VAR.S": (1,),
    "COUNTBLANK": (1,), "AVERAGEA": (1,), "MAXA": (1,), "MINA": (1,),
    "TRIM": (1,), "LOWER": (1,), "UPPER": (1,), "PROPER": (1,),
    "ABS": (1,), "POWER": (2,), "TRUNC": (2,),
    "TIME": (3,), "HOUR": (1,), "MINUTE": (1,), "SECOND": (1,),
    "ROW": (1,), "COLUMN": (1,), "ROWS": (1,), "COLUMNS": (1,),
    "ISBLANK": (1,), "ISTEXT": (1,), "ISLOGICAL": (1,), "ISNONTEXT": (1,), "TYPE": (1,),
    "ISEVEN": (1,), "ISODD": (1,), "ISERR": (1,), "ISERROR": (1,),
    "EXACT": (2,), "REPLACE": (4,), "REPT": (2,), "VALUE": (1,),
    "CONCAT": (3,), "_XLFN.CONCAT": (3,),
    "FV": (3,4,5), "PV": (3,4,5), "NPV": (2,), "SLN": (3,), "SYD": (4,),
    "DGET": (3,), "DPRODUCT": (3,), "DSTDEV": (3,), "DVAR": (3,),
    "IFS": (6,), "_XLFN.IFS": (6,), "SWITCH": (7,), "_XLFN.SWITCH": (7,), "NOT": (1,),
    "TRUE": (0,), "FALSE": (0,), "RAND": (0,), "RANDBETWEEN": (2,), "TODAY": (0,), "NOW": (0,),
    "WORKDAY": (3,), "DATEVALUE": (1,), "NETWORKDAYS": (3,), "WEEKNUM": (2,),
    "GEOMEAN": (1,), "HARMEAN": (1,), "PERCENTILE.INC": (2,), "_XLFN.PERCENTILE.INC": (2,),
    "EXP": (1,), "FACT": (1,), "SQRT": (1,), "SIGN": (1,), "QUOTIENT": (2,), "PRODUCT": (2,), "PI": (0,),
    "ADDRESS": (3,), "CELL": (2,), "AREAS": (1,), "LOOKUP": (3,), "INDIRECT": (1,), "OFFSET": (3,),
    "FIXED": (3,), "MDETERM": (1,),
}
PRECEDENCE = {"=":1,"<>":1,"<":1,">":1,"<=":1,">=":1,
              "&":2,"+":3,"-":3,"*":4,"/":4}


def tokenize(formula):
    if not isinstance(formula,str) or len(formula)>MAX_LENGTH or not formula.startswith("="):
        raise ValueError("unsupported formula")
    tokens=[]
    pos=1
    while pos<len(formula):
        match=TOKEN.match(formula,pos)
        if match is None:
            raise ValueError("unsupported token")
        kind=match.lastgroup
        value=match.group()
        if kind!="space":
            tokens.append((kind,value if kind=="string" else value.upper(),pos,match.end()))
            if len(tokens)>MAX_TOKENS:
                raise ValueError("formula token limit")
        pos=match.end()
    return tokens


def column_number(col):
    result=0
    for ch in col:
        result=result*26+ord(ch)-ord("A")+1
    return result


def column_name(n):
    result=""
    while n:
        n,digit=divmod(n-1,26)
        result=chr(ord("A")+digit)+result
    return result


def expand_refs(args):
    """Preserve order, multiplicity and anchors for one-dimensional ranges."""
    result=[]
    for arg in args:
        if arg[0]=="ref":
            result.append(arg)
        elif arg[0]=="range":
            start,end=arg[1].split(":")
            a,b=REF_PARTS.fullmatch(start),REF_PARTS.fullmatch(end)
            if not a or not b or a[1]!=b[1] or a[3]!=b[3]:
                return None
            if a[2]==b[2]:
                first,last=int(a[4]),int(b[4])
                if last<first or last-first+1>MAX_EXPANDED_REFS-len(result):
                    return None
                prefix="".join(a.groups()[:3])
                result.extend(("ref",prefix+str(row)) for row in range(first,last+1))
            elif a[4]==b[4]:
                first,last=column_number(a[2]),column_number(b[2])
                if last>16384 or last<first or last-first+1>MAX_EXPANDED_REFS-len(result):
                    return None
                suffix=a[3]+a[4]
                result.extend(("ref",a[1]+column_name(col)+suffix) for col in range(first,last+1))
            else:
                return None
        else:
            return None
        if len(result)>MAX_EXPANDED_REFS:
            return None
    return tuple(result)


def call_signature(name,args):
    if name in ("_XLFN.RANK.EQ","_XLFN.XLOOKUP","_XLFN.XMATCH","_XLFN.DAYS",
                "_XLFN.MODE.SNGL","_XLFN.STDEV.S","_XLFN.VAR.S","_XLFN.CONCAT",
                "_XLFN.IFS","_XLFN.SWITCH","_XLFN.PERCENTILE.INC"):
        name=name.removeprefix("_XLFN.")
    if name in ("SUM","AVERAGE","MAX"):
        refs=expand_refs(args)
        if refs is not None:
            args=refs
    elif name in ("VLOOKUP","HLOOKUP") and args[3] in (("bool","FALSE"),("call","FALSE",())):
        args=(*args[:3],("number","0"))
    elif name=="SUMIF" and len(args)==3 and args[0]==args[2] and args[0][0] in ("ref","range"):
        args=args[:2]
    elif name=="RANK.EQ" and len(args)==2:
        # Default descending order is identical to explicit order 0.
        args=(*args,("number","0"))
    elif name in ("XLOOKUP","XMATCH"):
        # Exact match and first-to-last search are documented defaults.
        # Preserve the explicit not-found argument of XLOOKUP.
        match_arity=5 if name=="XLOOKUP" else 3
        if len(args)==match_arity-1:
            args=(*args,("number","0"))
        if len(args)==match_arity:
            args=(*args,("number","1"))
    return ("call",name,args)


class Parser:
    def __init__(self,tokens):
        self.tokens=tokens
        self.i=0

    def peek(self):
        return self.tokens[self.i][1] if self.i<len(self.tokens) else None

    def take(self):
        if self.i>=len(self.tokens):
            raise ValueError("unexpected end")
        token=self.tokens[self.i]
        self.i+=1
        return token

    def expect(self,value):
        if self.peek()!=value:
            raise ValueError("unexpected token")
        self.take()

    def expression(self,minimum=1,depth=0):
        if depth>MAX_DEPTH:
            raise ValueError("formula depth limit")
        left=self.atom(depth)
        while self.peek() in PRECEDENCE and PRECEDENCE[self.peek()]>=minimum:
            op=self.take()[1]
            right=self.expression(PRECEDENCE[op]+1,depth+1)
            left=("binary",op,left,right)
        return left

    def atom(self,depth):
        kind,value,_,end=self.take()
        if kind in ("ref","range","number","string"):
            return (kind,value)
        if kind=="op" and value=="(":
            node=self.expression(depth=depth+1)
            self.expect(")")
            return node
        if kind=="name":
            if value in ("TRUE","FALSE") and self.peek()!="(":
                return ("bool",value)
            if value not in FUNCTIONS or self.peek()!="(" or self.tokens[self.i][2]!=end:
                raise ValueError("unsupported function or name")
            self.take()
            args=[]
            if self.peek()!=")":
                args.append(self.expression(depth=depth+1))
                while self.peek()==",":
                    self.take()
                    args.append(self.expression(depth=depth+1))
            elif FUNCTIONS[value]!=(0,):
                raise ValueError("unsupported empty call")
            self.expect(")")
            allowed=FUNCTIONS[value]
            if allowed is not None and len(args) not in allowed:
                raise ValueError("unsupported arity")
            return call_signature(value,tuple(args))
        raise ValueError("unsupported operand")


def signature(formula):
    try:
        parser=Parser(tokenize(formula))
        result=parser.expression()
        if parser.i!=len(parser.tokens):
            # Adjacent references can represent Excel's intersection operator.
            raise ValueError("trailing tokens")
        return result
    except (ValueError,RecursionError):
        return None


def equivalent(actual,accepted):
    key=signature(actual)
    return key is not None and any(key==signature(candidate) for candidate in accepted)
