# 断言样例集（20 条）

> 来源：Attention Is All You Need（Ashish Vaswani∗ Noam Shazeer∗，2017）。
> 用途：字段与拆解粒度的参考样例，**不是任何正式案例的答案**；每行均可回原文核对。

> 校验：以同一套规则（N1-N4）跑过 —— 关系合规 20/20，证据逐字 20/20，最小充分 20/20，违规 0。

| # | 主体 | 关系 | 客体 | 限定 | 证据定位 | 原文引句 |
|-|-|-|-|-|-|-|
| 1 | Transformer | REL:USES | self-attention and point-wise layers | {"section": "3"} | d1-p016 p.3 | The Transformer follows this overall architecture using stacked self-attention and point |
| 2 | model | REL:ACHIEVES | 28.4 BLEU | {"task": "WMT 2014 English-to-German", "metric": "BLEU", "value": "28.4"} | d1-p002 p.1 | Our model achieves 28.4 BLEU on the WMT 2014 English- to-German translation task, improv |
| 3 | transformer model | REL:OUTPERFORMS | previously reported models | {"task": "WMT 2014 English-to-German", "compared_to": "ensembles", "value": "2.0 BLEU"} | d1-p059 p.8 | 6 Results 6.1 Machine Translation On the WMT 2014 English-to-German translation task, th |
| 4 | encoder | REL:CONSISTS_OF | 6 identical layers | {"section": "3.1"} | d1-p017 p.3 | 3.1 Encoder and Decoder Stacks Encoder: The encoder is composed of a stack of N = 6 iden |
| 5 | Multi-head attention | REL:ENABLES | jointly attend to information | {"section": "3.2.2"} | d1-p028 p.5 | Multi-head attention allows the model to jointly attend to information from different re |
| 6 | Training | REL:REQUIRES | 3.5 days | {"resource": "8 P100 GPUs"} | d1-p059 p.8 | Training took 3.5 days on 8 P100 GPUs. |
| 7 | Self-attention layers | REL:ENABLES | constant number of sequential operations | {"section": "4"} | d1-p046 p.6 | As noted in Table 1, a self-attention layer connects all positions with a constant numbe |
| 8 | Transformer | REL:GENERALIZES_TO | English constituency parsing | {"task": "constituency parsing"} | d1-p002 p.1 | We show that the Transformer generalizes well to other tasks by applying it successfully |
| 9 | weight matrix | REL:USES | embedding layers and pre-softmax linear transformation | {"section": "3.4"} | d1-p037 p.5 | In our model, we share the same weight matrix between the two embedding layers and the p |
| 10 | sequence transduction models | REL:CONSISTS_OF | encoder and decoder | {"section": "1"} | d1-p002 p.1 | Attention Is All You Need Ashish Vaswani∗ Noam Shazeer∗ Łukasz Kaiser∗ Abstract The domi |
| 11 | attention function | REL:USES | three different ways of computing | {"section": "3.2"} | d1-p031 p.5 | 3.2.3 Applications of Attention in our Model The Transformer uses multi-head attention i |
| 12 | attention | REL:IS_A | scaled dot-product attention | {"section": "3.2.1"} | d1-p003 p.1 | Noam proposed scaled dot-product attention, multi-head attention and the parameter-free  |
| 13 | dot-product attention | REL:USES | dot products of queries and keys | {"section": "3.2.1"} | d1-p022 p.4 | We compute the dot products of the query with all keys, divide each by √dk, and apply a  |
| 14 | positional encodings | REL:USES | input embeddings | {"section": "3.5"} | d1-p039 p.6 | To this end, we add "positional encodings" to the input embeddings at the bottoms of the |
| 15 | residual connection | REL:USES | layer normalization | {"section": "5.4"} | d1-p017 p.3 | We employ a residual connection [11] around each of the two sub-layers, followed by laye |
| 16 | dropout | REL:USES | sums of the embeddings and the positional encodings | {"section": "5.4"} | d1-p057 p.8 | In addition, we apply dropout to the sums of the embeddings and the positional encodings |
| 17 | Adam optimizer | REL:USES | β1 = 0.9, β2 = 0.98 | {"section": "5.3"} | d1-p053 p.7 | 5.3 Optimizer We used the Adam optimizer [20] with β1 = 0.9, β2 = 0.98 and ϵ = 10−9. |
| 18 | learning rate schedule | REL:REQUIRES | warmup steps | {"section": "5.3"} | d1-p054 p.7 | lrate = d−0.5 model · min(step_num−0.5, step_num · warmup_steps−1.5) (3) This correspond |
| 19 | training | REL:USES | label smoothing | {"section": "5.4"} | d1-p058 p.8 | Label Smoothing During training, we employed label smoothing of value ϵls = 0.1 [36]. |
| 20 | beam search | REL:USES | beam size of 4 | {"section": "6.1"} | d1-p061 p.8 | We used beam search with a beam size of 4 and length penalty α = 0.6 [38]. |
