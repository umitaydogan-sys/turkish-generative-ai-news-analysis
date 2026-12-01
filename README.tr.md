# Türkçe üretken yapay zekâ haberlerinin analizi — ayrıntılı kullanım kılavuzu

Bu depo, **Türkiye'de Dijital Haberlerde Üretken Yapay Zekânın Çerçevelenmesi: BERTopic ve BERTurk Temelli Bir Doğal Dil İşleme Araştırması** çalışmasının veri toplama ve analiz kodlarını içerir.

**Depo adresi:** https://github.com/umitaydogan-sys/turkish-generative-ai-news-analysis

## 1. Çalışmanın kapsamı ve sorumluluk

İncelenen haber dönemi 1 Ocak 2023–31 Aralık 2025, kaydedilen veri toplama tarihi 26 Temmuz 2026'dır. Analiz birimi haber başlığıdır. Google News RSS üzerinden 144 aylık sorgu yürütülmüş; 3.539 kayıt dil, ilgililik ve tekilleştirme aşamalarından sonra 1.913 başlığa indirilmiştir. GDELT sınaması HTTP 429 yanıtı vermiş ve ana veri setine GDELT kaydı eklenmemiştir.

**Veri toplama ve analiz betikleri OpenAI Codex tarafından geliştirilmiş ve çalıştırılmıştır. Yazar; kodları, veri toplama ve analiz sürecini, üretilen çıktıları ve makalede sunulan sonuçları incelemiş ve doğrulamıştır. Nihai bilimsel sorumluluk yazara aittir.**

Yazarın araştırmayı doğrulaması, başlıkları tek tek iletişimsel çerçevelere kodlamaktan ayrı bir işlemdir. Kayıtlı veri setinde 900 kurallı zayıf etiket vardır; insan tarafından çerçeve kategorilerine kodlanmış kayıt sayısı sıfırdır. Sınıflandırma puanları bu etiketlerle uyumu ölçer. Ayrıntılar: [yöntem ve sonuçlar](docs/METHODS.md), [Codex katkısı ve yazar doğrulaması](docs/PROVENANCE.md).

## 2. Hangi yolu seçmeliyim?

- **Makalede verilen sayıları görmek:** `reference/results/` altındaki CSV ve JSON dosyalarını açın. Model çalıştırmanız gerekmez.
- **Aynı veri setini yeniden analiz etmek:** `tools/create_workdir.py` ile ayrı bir çalışma klasörü oluşturun ve sabit veri kopyasını kullanın.
- **Güncel haberleri toplamak:** Ayrı çalışma klasöründe `01_download_data.py` ile başlayın. Sonuçların makaledeki sayılarla aynı olması beklenmez.
- **Başka bir dönem veya sorgu incelemek:** Yeni çalışma kopyasında `scripts/config.py` içindeki dönem ve sorguları değiştirin. Yeni veriye ait sonuçları ayrı raporlayın.

Depodaki `snapshot/` ve `reference/` dizinleri kaydedilmiş araştırma malzemesidir. Analizlerin çalışma çıktıları bunların üzerine yazılmamalıdır. Kodun varsayılan çıktı dosyaları yeniden çalıştırmada aynı adla yazılır; bu yüzden ayrı çalışma klasörü kullanılır.

## 3. Klasörleri ve dosyaları anlama

| Yol | İşlev |
| --- | --- |
| `scripts/` | Veri indirme, temizleme, tekilleştirme, örnekleme, modelleme, değerlendirme ve çıktı üretme kodları |
| `tools/check_release.py` | Dağıtılan dosyaların hash değerlerini, temel sayıları ve Python sözdizimini denetler; internete çıkmaz |
| `tools/create_workdir.py` | Kaydedilmiş verileri ve kodu yeni, boş bir çalışma klasörüne kopyalar |
| `snapshot/data_raw/` | Haber başlıkları ve arama üstverisinin ilk CSV kaydı |
| `snapshot/data_clean/` | Temizlenmiş, elenmiş, tekilleştirilmiş ve etiketlenmiş kayıtlar |
| `snapshot/data_sample/` | 900 kayıtlık zayıf etiket örneklemi ve 180 kayıtlık boş insan kodlama formu |
| `snapshot/supplementary/` | Sorgular, eleme kayıtları ve model parametreleri |
| `reference/results/` | Makaledeki analizlerin kaydedilmiş sayısal çıktıları |
| `reference/models/` | Model ayarları; model ağırlıkları bu depoda yoktur |
| `sources/` | Çerçeve tanımları ve kaynakça üstverisi |
| `docs/` | Ayrıntılı çalıştırma ve yöntem belgeleri |

`corpus` ve `discovered` içeren bazı **teknik dosya/sütun adları**, özgün kod ve dosya bağlantıları bozulmasın diye korunmuştur. Açıklamalarda bunlar haber başlığı veri seti ve arama kayıtları olarak adlandırılır. Bir CSV'yi yeniden adlandırmak, o dosyayı okuyan betiklerin de değiştirilmesini gerektirir.

## 4. Kurulum

Özgün ortam Python 3.11.9 kullanmıştır. Önce Git ve Python'un kurulu olduğunu denetleyin:

```powershell
git --version
py -3.11 --version
git clone https://github.com/umitaydogan-sys/turkish-generative-ai-news-analysis.git
cd turkish-generative-ai-news-analysis
py -3.11 tools/check_release.py
py -3.11 tools/create_workdir.py --destination ../turkish-generative-ai-news-replay
cd ../turkish-generative-ai-news-replay
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

Sanal ortamı etkinleştirmek zorunlu değildir; yukarıdaki açık Python yolu PowerShell yürütme ilkesi sorunlarını önler. Linux/macOS karşılıkları ve kurulum ayrıntıları [USAGE.md](docs/USAGE.md) içindedir. Makine öğrenmesi paketleri ve ilk model indirmeleri disk alanı ve internet bağlantısı gerektirir; ölçülmemiş bir RAM/süre garantisi verilmez. Analiz betiklerini çalıştırmak için Codex hesabı veya OpenAI API anahtarı gerekmez.

## 5. Sabit veri setinden adım adım analiz

Tüm komutları **oluşturduğunuz çalışma klasörünün kökünde** çalıştırın. Her komutun başarılı tamamlanmasını bekleyin; bir hata varsa sonraki aşamaya geçmeden nedenini çözün.

### 5.1. Betimsel sonuçlar

```powershell
.\.venv\Scripts\python.exe scripts/05_descriptive_analysis.py
```

Bu adım `data_clean/news_corpus_clean.csv` ve `frame_coded_dataset.csv` dosyalarını okur. Yıl/ay/kaynak dağılımlarını, zayıf etiket dağılımlarını ve tanısal istatistik dosyalarını `results/` altına yazar. Sabit veri setinde yıllara göre başlık sayıları 387, 461 ve 1.065'tir. Zayıf etiketler üzerindeki ki-kare çıktısı çıkarımsal sonuç olarak yorumlanmaz.

### 5.2. BERTopic ve alternatif kümeleme

```powershell
.\.venv\Scripts\python.exe scripts/06_topic_modeling.py
```

Başlıklar `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` ile 384 boyutlu temsillere dönüştürülür. UMAP ve HDBSCAN çalıştırılır. Minimum küme büyüklüğü veri sayısından hesaplanır; 1.913 başlık için 19, alternatif çözümde 29'dur. Kayıtlı sonuç 19 konu ve 226 aykırı başlıktır. ARI yalnızca iki çözümde de kümelenen 1.664 başlık için hesaplanmıştır.

Yeni çalıştırılan kümelerin kimliklerini ve temsilci başlıklarını inceleyin. `06b_review_topic_labels.py` içindeki `TOPIC_LABELS` sözlüğü **özgün 19 konulu çözüme özgüdür**. Yeni veriye veya kimlikleri değişmiş bir çözüme otomatik uygulanmaz. Sözlüğün uygunluğunu denetledikten sonra:

```powershell
.\.venv\Scripts\python.exe scripts/06b_review_topic_labels.py
```

Bu betik konu adları/anahtar sözcük sunumunu düzenler; insan kodlaması yapmaz. Tarihsel `human_reviewed_name=False` alanı ve bekleyen inceleme yazıları kayıtlı çalıştırmaya aittir. Güncel yazar doğrulaması `author_validation.json` dosyasındadır.

### 5.3. Sözcük tabanlı modeller ve BERTurk

```powershell
.\.venv\Scripts\python.exe scripts/07_train_baselines.py
.\.venv\Scripts\python.exe scripts/08_train_berturk.py
.\.venv\Scripts\python.exe scripts/09_evaluate_models.py
.\.venv\Scripts\python.exe scripts/10_explainability.py
```

`07`, çoğunluk temelini, TF-IDF + lojistik regresyonu ve doğrusal SVM'yi eğitir. `08`, `dbmdz/distilbert-base-turkish-cased` temsilini dondurulmuş tutar ve bunun üzerinde lojistik sınıflandırıcı eğitir; dönüştürücüyü uçtan uca ince ayarlamaz. `09`, test performansı, 1.000 bootstrap tekrarından güven aralığı, sınıf puanları, hata kayıtları ve karışıklık matrisi üretir. `10`, model katsayılarını inceler; varsayılan analiz SHAP/LIME çalıştırması değildir.

Kayıtlı en yüksek macro-F1 SVM için yaklaşık 0,390'dır; bu sayı gerçek insan çerçevelerine karşı doğruluk iddiası değildir. Dosya listesi ve model adları [METHODS.md](docs/METHODS.md) içinde açıklanır.

### 5.4. Tablolar ve şekiller

```powershell
.\.venv\Scripts\python.exe scripts/11_generate_tables.py
.\.venv\Scripts\python.exe scripts/12_generate_figures.py
```

`11`, `tables/` altında CSV/Markdown tablolarını, veri sözlüğünü ve parametre tablosunu üretir. `12`, `figures/` altında Türkçe/İngilizce PNG şekillerini üretir. Bütün modelleri yeniden eğitmeden kaydedilmiş `results/` dosyalarından sunum çıktılarını üretmek de mümkündür; kullanılan sonuç dosyalarının aynı sürüme ait olduğunu kaydedin. İlk şekillerdeki bazı metinler tarihsel kodun ifadeleridir; son makale düzeninin birebir çıktısı oldukları varsayılmaz.

## 6. Yeni veri toplama

Yeni bir çalışma klasöründe:

```powershell
.\.venv\Scripts\python.exe scripts/01_download_data.py --pause 1
.\.venv\Scripts\python.exe scripts/02_clean_data.py
.\.venv\Scripts\python.exe scripts/03_deduplicate.py
.\.venv\Scripts\python.exe scripts/04_sample_and_code.py
```

Ardından 5. bölümdeki analiz sırasını izleyin; konu adlarını yeni kümelere göre inceleyin. `--pause 1` istekler arasında bir saniye bekler. `--skip-gdelt-probe` yalnızca GDELT fizibilite sınamasını atlar; Google News sorgularını atlamaz. Küçük ağ denemesi için `--limit-windows 1 --skip-gdelt-probe --pause 1` kullanabilirsiniz; bu tam veri seti değildir ve örnekleme/eğitim için yetersiz kalabilir. İndirme betiğinin sıfır çıkış kodu bütün HTTP isteklerinin başarılı olduğunu garanti etmez; `supplementary/search_queries.csv` dosyasındaki durum ve hata sütunlarını inceleyin.

## 7. İsteğe bağlı tam metin erişim sınaması

```powershell
.\.venv\Scripts\python.exe scripts/04b_resolve_articles.py --target 360 --workers 2 --pause 1
```

Bu aşama `04` sonrasında çalıştırılır. 360 kayıtlık bağlantı örnekleminden tam metin erişimini sınar; ana başlık analizleri için zorunlu değildir. Robots denetimi ve erişim hataları kaydedilir. Çıkarılan gövdeler `data_raw/fulltext_local_research_only.jsonl` dosyasında yerel tutulur ve bu depoya eklenmez. Erişim üstverisi `data_clean/article_resolution_metadata.csv` dosyasına yazılır; `04b` mevcut temiz veri dosyalarına da sütunlar ekler.

## 8. Belge yardımcıları ve son makale

`13_consistency_checks.py`, kaynakça denetimi yapılmış dosyaları da bekler ve tarihsel taslak beyanları yeniden üretir. `14_build_documents.py`, `templates/JAIDA_official_template.docx` şablonunu gerektirir; bu üçüncü taraf Word şablonu dağıtımda yoktur. `--staging` seçeneği çıktıyı `tmp/staging/` altına yazar. `finalize_quality_control.py` önceki taslakları kopyalar ve geçmiş kontrol raporlarını üretir; yeni editoryal makale için otomatik son onay değildir. Bu betikleri varsayılan analiz sırasına dahil etmeyin.

PDF'ye Word ile dönüşüm yardımcıları Windows, Microsoft Word ve ayrı `pywin32` kurulumu gerektirir. Konu/sınıflandırma analizleri Word gerektirmez. Ayrıntılar: [USAGE.md](docs/USAGE.md).

## 9. Sonuçları denetleme ve destek

Çalışma dizininizdeki sonuçları `reference/results/` ile karşılaştırın; ham sayılarla başlayın, ardından konu dağılımını, ortak başlık kümesini ve model puanlarını inceleyin. Sayılar uyuşmazsa girdilerin hash değerlerini, yazılım sürümlerini, sorgu zamanlarını ve ayarları kontrol edin. Tohumun aynı olması, farklı girdi veya model sürümlerini eşitlemez.

Hata bildirirken komutu, Python/işletim sistemi sürümünü, başarısız adımı ve kimlik bilgisi içermeyen hata metnini paylaşın. Tam haber metinlerini veya hesap anahtarlarını eklemeyin. Yaygın hatalar [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) içindedir.

## 10. Atıf, sürüm ve haklar

Makaleye ve bu depoya atıf verin; kullandığınız commit veya sürüm etiketini yazın. Dergi yayın bilgisi/DOI kesinleştiğinde eklenecektir. Kod için henüz açık kaynak lisansı belirlenmemiştir. Haber içeriklerinin ve kullanılan bağımlılıkların hakları ayrıca geçerlidir: [LICENSING.md](docs/LICENSING.md).
