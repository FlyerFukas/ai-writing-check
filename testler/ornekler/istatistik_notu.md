# Biyoistatistik: olabilirlik ve olasılık

Bu derste istatistik ve matematik temellerini kritik bir gözle tekrar ettik. Olabilirlik fonksiyonu, verilen veride parametrenin ne kadar uygun olduğunu gösterir. Olasılık ise sonuç uzayında tanımlıdır.

PPV, test sonucu pozitif çıkanların gerçekten hasta olma oranıdır. Hesap toplu işte de aynı kalır; her hasta için ayrı ayrı yapılmaz.

```r
model <- glm(durum ~ yas + cinsiyet + sigara + alkol + bmi + kolesterol + tansiyon, family = binomial, data = veri)
summary(model)
```

Formül: $P(A|B) = P(B|A) P(A) / P(B)$ ve ayrıca $$\hat{\beta} = (X^T X)^{-1} X^T y$$ olarak yazılır.

| Değişken | Ortalama | SS |
|---|---|---|
| Yaş | 54,2 | 11,3 |

Etik kurul onayı alındı. Pratik uygulamada istatistiksel güç 0,80 seçildi.
