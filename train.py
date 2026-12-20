"""Optional offline English adapter. Close the studio before running this command."""
import hashlib
import os
import sys
from pathlib import Path

import numpy as np
from locations import DATA
from voice import RATE, Speaker, load_wav, prepare_ref, split_text
from reading import spoken


def extract(s, samples, text, profile):
    """Run teacher forcing on the matching prompt and recorded speech tokens."""
    data = prepare_ref(samples)[0]
    def codes(x):
        return s.encoder.run(None, {"audio_values": x[None]})[1][0]
    label = codes(data[:10*RATE])
    if len(data) > 10*RATE:
        tail = codes(data[-10*RATE:])
        n = round((len(data)-10*RATE)/960)
        if n:
            label = np.r_[label, tail[-n:]]
    def embed(ids,pos):
        return s.embed.run(None, dict(input_ids=ids,position_ids=pos,
                        exaggeration=np.array([.5],dtype='f')))[0]
    prompt = ' '.join(split_text(spoken(text),'en'))
    ids = np.array([s.tok.encode('[en]'+prompt).ids],dtype='int64')
    text_emb = embed(ids,np.where(ids>=6561,0,np.arange(ids.size)[None]-1).astype('int64'))
    tokens = np.array([label],dtype='int64')
    audio_emb = embed(tokens, np.arange(1,len(label)+1,dtype='int64')[None])
    inputs = np.concatenate([profile[0],text_emb,audio_emb],axis=1)
    past = {k:np.empty((1,16,0,64),dtype='f') for k in s.keys}
    logits,hidden = s.lm.run(['logits',s.out_names[-1]],dict(inputs_embeds=inputs,
                   attention_mask=np.ones((1,inputs.shape[1]),'int64'),**past))
    return compress(hidden[0,-len(label)-1:-1],logits[0,-len(label)-1:-1],label)


def compress(hidden,logits,labels):
    """Keep only the candidates used by the loss, one recording at a time."""
    import torch as t
    scores=t.from_numpy(logits).float()
    targets=t.from_numpy(labels).long()
    ids=scores.topk(128,dim=-1).indices
    missing=(ids!=targets[:,None]).all(1)
    ids[missing,-1]=targets[missing]
    index=(ids==targets[:,None]).long().argmax(1)
    return t.from_numpy(hidden.copy()),scores.gather(1,ids),ids,index,scores.shape[1]


def train(examples,steps=6):
    import torch as t
    import torch.nn.functional as fn
    t.set_num_threads(min(5,os.cpu_count() or 1))
    t.manual_seed(241)
    vocab=examples[0][-1]
    h,prior,candidates,target_index=[t.cat(col) for col in zip(*(r[:4] for r in examples))]
    h=fn.normalize(h.float(),dim=1)*32
    weights=t.cat([t.full((len(r[0]),),1./len(r[0])) for r in examples])/len(examples)
    A = t.nn.Parameter(t.randn(h.shape[1],32)*.03125)
    B = t.nn.Parameter(t.zeros(32,vocab))
    opt = t.optim.AdamW([{'params':[A],'lr':.0003},{'params':[B],'lr':.0015}],weight_decay=.04)
    for step in range(steps):
        opt.zero_grad()
        # Accumulate the original full-batch loss in bounded blocks.
        total=t.zeros(())
        for start in range(0,len(h),256):
            sl=slice(start,start+256)
            delta=(fn.dropout(h[sl],.25,True)@A@B).gather(1,candidates[sl])
            scores=prior[sl]+delta
            loss=fn.cross_entropy(scores,target_index[sl],reduction='none')
            reg=fn.kl_div(scores.log_softmax(1),prior[sl].softmax(1),reduction='none').sum(1)
            partial=((loss+.55*reg)*weights[sl]).sum()+.015*delta.square().sum()/prior.numel()
            if not t.isfinite(partial):
                raise ValueError("Training diverged. No changes saved.")
            partial.backward()
            total+=partial.detach()
        t.nn.utils.clip_grad_norm_([A,B],1.)
        opt.step()
        print(f"Step {step+1}/{steps}  loss {total.item():.4f}",flush=True)
    return A.detach().numpy(),B.detach().numpy()


def main():
    from studio import refs,entries
    records = [r for r in reversed(entries(refs)) if r['lang']=='en' and r['text'].strip()]
    if not 2<=len(records)<=64:
        sys.exit("Save 2 to 64 English recordings with accurate transcripts first.")
    if any(r['duration']>20 for r in records):
        sys.exit("For training, use takes of 20 seconds or less.")
    if '--confirm' not in sys.argv:
        sys.exit("Review your transcripts, close Tını and run train.py --confirm to replace your local adapter.")
    import torch
    samples = [load_wav(refs/(r['id']+'.wav')) for r in records]
    keys = [hashlib.sha256(x.tobytes()).hexdigest() for x in samples]
    if len(set(keys))!=len(keys):
        sys.exit("Duplicate recordings found. Keep one copy of each.")
    s=Speaker()
    profile=s.condition(samples)
    examples=[]
    for i,(x,record) in enumerate(zip(samples,records),1):
        print(f"Encoding {i}/{len(samples)}",flush=True)
        examples.append(extract(s,x,record['text'],profile))
    del s, samples, profile
    A,B=train(examples)
    dest=DATA/'KisiselModel'/'ses.npz'
    dest.parent.mkdir(parents=True,exist_ok=True)
    temp=dest.with_name('training.tmp.npz')
    np.savez(temp,A=A,B=B,keys=np.array(keys),steps=6,rank=32)
    temp.replace(dest)
    print("Local adapter saved. Restart Sesim. Keep this file private.")

if __name__=='__main__':
    main()
