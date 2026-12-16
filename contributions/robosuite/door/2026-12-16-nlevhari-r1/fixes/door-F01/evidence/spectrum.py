import numpy as np
from model import arm,hand,fields
def tensor(d):
    return np.array([[float(d[''.join(sorted((x,y)))]) for x in 'xyz'] for y in 'xyz'])
if __name__=='__main__':
    for dct in [fields('fer_arm'),arm,hand,fields('gaz')]:
        for key,d in dct.items():
            if 'xx' not in d:continue
            I=tensor(d)
            for m in [I, 2*np.diag(I.diagonal())-I]:
                e=np.linalg.eigvalsh(m)
                print(key,('orig' if m is I else 'flip'),e, 'margin', e[0]+e[1]-e[2], 'sides', np.sqrt(np.maximum(0,6*(m.trace()-2*e)/float(d['mass']))))
