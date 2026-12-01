# 断言样例集（20 条）

> 来源：Attention Is All You Need（Ashish Vaswani∗ Noam Shazeer∗，2017）。
> 用途：字段与拆解粒度的参考样例，**不是任何正式案例的答案**；每行均可回原文核对。

> 校验（同一套 N1–N5 规则，2026-12-01 重跑）：关系合规 20/20，证据逐字 20/20，最小充分 20/20，违规 0。

| # | 主体 | 关系 | 客体 | 限定 | 证据定位 | 原文引句 |
|-|-|-|-|-|-|-|
| 1 | Transformer | REL:USES | attention mechanisms | {"section": "1"} | d1-p002 p.1 | We propose a new simple network architecture, the Transformer, based solely on attention mechani |
| 2 | Transformer | REL:CONSISTS_OF | encoder and decoder stacks | {"section": "3"} | d1-p016 p.3 | The Transformer follows this overall architecture using stacked self-attention and point-wise, f |
| 3 | positional encodings | REL:USES | input embeddings | {"section": "3.5"} | d1-p039 p.6 | To this end, we add "positional encodings" to the input embeddings at the bottoms of the encoder |
| 4 | positional encodings | REL:COMPARED_WITH | embeddings | {"section": "3.5"} | d1-p039 p.6 | The positional encodings have the same dimension dmodel as the embeddings, so that the two can b |
| 5 | attention | REL:USES | dot products and softmax | {"section": "3.2.1"} | d1-p022 p.4 | We compute the dot products of the query with all keys, divide each by √dk, and apply a softmax  |
| 6 | scaled dot-product attention | REL:USES | masking out illegal connections | {"section": "3.2.3"} | d1-p034 p.5 | We implement this inside of scaled dot-product attention by masking out (setting to −∞) all valu |
| 7 | decoder | REL:USES | softmax function | {"section": "3.4"} | d1-p037 p.5 | We also use the usual learned linear transfor- mation and softmax function to convert the decode |
| 8 | decoder | REL:CONSISTS_OF | third sub-layer | {"section": "3.1"} | d1-p018 p.3 | In addition to the two sub-layers in each encoder layer, the decoder inserts a third sub-layer,  |
| 9 | Multi-head attention | REL:ENABLES | jointly attend to information | {"section": "3.2.2"} | d1-p028 p.5 | Multi-head attention allows the model to jointly attend to information from different representa |
| 10 | residual connection | REL:PART_OF | sub-layers | {"section": "3.1"} | d1-p017 p.3 | We employ a residual connection [11] around each of the two sub-layers, followed by layer normal |
| 11 | residual connections | REL:USES | layer normalization | {"section": "3.1"} | d1-p018 p.3 | Similar to the encoder, we employ residual connections around each of the sub-layers, followed b |
| 12 | Transformer (big) | REL:USES | dropout rate Pdrop = 0.1 | {"section": "6.2", "value": "0.1"} | d1-p060 p.8 | The Transformer (big) model trained for English-to-French used dropout rate Pdrop = 0.1, instead |
| 13 | dropout | REL:ENABLES | avoiding over-fitting | {"section": "7.2"} | d1-p067 p.9 | We further observe in rows (C) and (D) that, as expected, bigger models are better, and dropout  |
| 14 | training | REL:USES | label smoothing | {"section": "5.4"} | d1-p058 p.8 | Label Smoothing During training, we employed label smoothing of value ϵls = 0.1 [36]. |
| 15 | decoding | REL:USES | beam search | {"section": "6.1"} | d1-p061 p.8 | We used beam search with a beam size of 4 and length penalty α = 0.6 [38]. |
| 16 | model | REL:ACHIEVES | 28.4 BLEU | {"task": "WMT 2014 English-to-German", "metric": "BLEU", "value": "28.4"} | d1-p002 p.1 | Our model achieves 28.4 BLEU on the WMT 2014 English- to-German translation task, improving over |
| 17 | Transformer | REL:COMPARED_WITH | previous state-of-the-art models | {"section": "6.1"} | d1-p056 p.8 | Table 2: The Transformer achieves better BLEU scores than previous state-of-the-art models on th |
| 18 | label smoothing | REL:CORRELATES_WITH | accuracy and BLEU score | {"section": "5.4"} | d1-p058 p.8 | This hurts perplexity, as the model learns to be more unsure, but improves accuracy and BLEU sco |
| 19 | single-head attention | REL:REDUCES | 0.9 BLEU | {"value": "0.9 BLEU", "section": "6.3"} | d1-p066 p.9 | While single-head attention is 0.9 BLEU worse than the best setting, quality also drops off with |
| 20 | encoder-decoder models | REL:USES | attention mechanism | {"section": "1"} | d1-p002 p.1 | The best performing models also connect the encoder and decoder through an attention mechanism. |
