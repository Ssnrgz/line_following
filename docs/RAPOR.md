# Şerit Takibi ve Dur İşareti Algılama Sistemi Proje Raporu

> Bu rapor projenin ilk sürümünü anlatır. v1.0.0 ile gelen güvenlik değişiklikleri (çizgi kaybolunca ve veri bayatlayınca durma, `NaN` ile "çizgi yok" bildirimi) [README](../README.md) dosyasında özetlenmiştir.

### 1. Giriş

Amaç, bir mobil robotun (TurtleBot3 Waffle) üzerindeki RGB kamera verilerini kullanarak belirlenen parkurda otonom olarak şerit takibi yapmasını ve belirlenen dur nesnesini algılayarak buna uygun tepkiler vermesini sağlamaktır. Sistem, görüntü işleme ve robot kontrolü olmak üzere iki ana disiplini birleştirir.

### 2. Sistem Mimarisi ve Publish/Subscribe Yapısı

Proje, ROS2 mimarisinin temeli olan Düğüm (Node) tabanlı dağıtık bir yapı üzerine kurulmuştur. Sistem üç ana düğümden oluşur:

- lane_node: Görüntüyü işler ve şerit hatasını hesaplar.
- stop_sign_node: Görüntüde dur işaretini arar.
- lane_follow_controller: Sensör verilerini alıp motor komutlarını üretir.

#### 2.1. Publish/Subscribe Mimarisinin Avantajları

Projenin tek parça bir kod yerine, modüler Pub/Sub yapısının tercih    edilmesinin sağladığı  avantajlar şunlardır:

- Modülerlik ve Bakım Kolaylığı: Her düğüm sadece kendi görevine odaklanır. Örneğin, şerit algılama algoritmasını değiştirmek istediğimizde, motor kontrol koduna dokunmamıza gerek kalmaz.
- Bağımsız Test Edilebilirlik: Görüntü işleme düğümleri, robot hareket etmeden (sadece kamera açıkken) veya önceden kaydedilmiş videolar (rosbag) üzerinde test edilebilir. Benzer şekilde kontrolcü, sahte (mock) verilerle test edilebilir.
- Veri Akışı Şeffaflığı: rqt_graph veya ros2 topic echo gibi araçlarla düğümler arasındaki veri akışı (hata oranı, tespit durumu) anlık olarak izlenebilir, bu da hata ayıklamayı (debugging) büyük ölçüde hızlandırır.

2.2. Haberleşme Arayüzleri ve Veri Yapıları

Sistem mimarisinde algılama (perception) ve kontrol (control) katmanları arasındaki veri akışı, ROS2 topic yapısı üzerinden asenkron olarak sağlanmaktadır. Projede kullanılan özelleştirilmiş topic tanımları ve veri yapıları şunlardır:

A. Şerit Hatası Arayüzü: /vision/lane_error

- Mesaj Tipi: std_msgs/msg/Float32
- Yayıncı (Publisher): lane_node
- Abone (Subscriber): lane_follow_controller
- Açıklama: Görüntü işleme düğümü tarafından hesaplanan, robotun şerit merkezinden olan yanal sapma miktarını taşır. Bu veri, kontrolcünün direksiyon (angular.z) komutunu üretmesi için referans "Hata" (Error) girdisi olarak kullanılır.
- Veri Yapısı ve Anlamlandırma: Veri, görüntü çözünürlüğünden bağımsız çalışabilmek adına normalize edilmiş bir float değerdir.
  - Değer Aralığı: [-1.0, +1.0]
  - 0.0: Robot şeridin tam merkezindedir (Hata yok).
  - Pozitif (+) [0.0 ... 1.0]: Şerit görüntünün solunda kalmıştır (Robot sağa kaymıştır). Kontrolcü sola dönüş üreterek hatayı kapatır.
  - Negatif (-) [-1.0 ... 0.0]: Şerit görüntünün sağında kalmıştır (Robot sola kaymıştır). Kontrolcü sağa dönüş üreterek hatayı kapatır.

B. Dur İşareti Tespit Arayüzü: /vision/stop_detected

- Mesaj Tipi: std_msgs/msg/Bool
- Yayıncı (Publisher): stop_sign_node
- Abone (Subscriber): lane_follow_controller
- Açıklama: Kamera görüş alanında geçerli kriterlere (renk ve şekil) uyan bir "Dur İşareti" (Stop Sign) olup olmadığını bildiren ikili (binary) durum bayrağıdır. Kontrolcü bu veriyi en yüksek öncelikli kesme (interrupt) sinyali olarak işler.
- Veri Yapısı ve Anlamlandırma:
  - True (1): Dur işareti tespit edildi. Otonom sürüş askıya alınır, lineer ve açısal hızlar sıfırlanarak robot durdurulur.
  - False (0): Dur işareti tespit edilmedi veya nesne görüş alanından çıktı. Şerit takip algoritması devreye girer ve robot hareketine devam eder.

### 3. Kullanılan Görüntü İşleme Yöntemleri

Görüntü işleme adımları, robotun çevresel farkındalığını sağlamak için OpenCV kütüphanesi kullanılarak gerçekleştirilmiştir.

#### A. Şerit Tespiti (lane_node)

Şerit takibinin kararlı olması için aşağıdaki yöntemler uygulanmıştır:

- ROI (Region of Interest - İlgi Alanı): Görüntünün tamamı yerine, sadece yolun göründüğü alt kısım (örn. %70-%95 aralığı) işlenmiştir. Bu işlem, ufuk çizgisindeki veya çevredeki gürültüleri filtreler ve işlemci yükünü azaltır.
- Gri Dönüşüm ve Eşikleme (Thresholding): RGB görüntü gri tonlamaya çevrilmiş ve cv2.threshold kullanılarak belirli bir parlaklık seviyesinin üzerindeki pikseller (beyaz şeritler) ayrıştırılmıştır.
- Kontur Analizi ve Merkez Bulma: cv2.findContours ile beyaz alanların sınırları belirlenmiş ve cv2.contourArea ile gürültüler (küçük beyaz lekeler) elenmiştir. Şeridin ağırlık merkezi (centroid) cv2.moments kullanılarak hesaplanmıştır.
- Hata Normalizasyonu: Robotun merkeze olan uzaklığı piksel cinsinden değil, görüntü genişliğine oranla -1.0 (Sağ) ile +1.0 (Sol) arasında normalize edilmiştir. Bu, kontrolcünün görüntü boyutundan bağımsız çalışmasını sağlar.

#### B. Dur İşareti Tespiti (stop_sign_node)

Kırmızı bir nesnenin (Dur işareti) tespiti için şu adımlar izlenmiştir:

- HSV Renk Uzayı: Işık değişimlerinden daha az etkilenmek için BGR yerine HSV (Hue, Saturation, Value) renk uzayı kullanılmıştır.
- Renk Maskeleme: Kırmızı rengin HSV uzayındaki iki ayrı aralığı (0-10 ve 160-180) birleştirilerek maskeleme yapılmıştır.
- Morfolojik İşlemler: Maske üzerindeki gürültüleri temizlemek için "Açma" (Opening) işlemi uygulanmıştır.
- Şekil ve Boyut Analizi: Tespit edilen kırmızılığın sadece bir leke değil, bir levha olduğundan emin olmak için "En-Boy Oranı" (Aspect Ratio) kontrol edilmiş (kareye yakınlık) ve minimum alan eşiği (min_area) uygulanmıştır.

### 4. Olası Yanlış Algılamalar ve Çözüm Önerileri

Proje geliştirme sürecinde karşılaşılan veya karşılaşılabilecek potansiyel sorunlar ve uygulanan çözümler şunlardır:

Olası Sorun (Yanlış Algılama)

Nedeni

Çözüm Önerisi / Uygulanan Yöntem

Işık Yansıması / Parlama

Zemindeki parlak yüzeylerin beyaz şerit gibi algılanması.

ROI Daraltma: Sadece robotun yakınını incelemek.

Adaptif Threshold: Sabit değer yerine ortama göre değişen eşik kullanmak.

Kırmızı Arka Plan Gürültüsü

Ortamdaki diğer kırmızı nesnelerin (kıyafet, duvar vb.) dur işareti sanılması.

Geometrik Kontrol: Sadece rengi değil, nesnenin en-boy oranını (kare/sekizgen formunu) kontrol etmek.

Titreme (Osilasyon)

Robotun düz yolda sürekli sağ-sol yapması (kamera gürültüsü).

Ölü Bölge (Dead Zone): Hata belirli bir eşiğin altındaysa direksiyonu kilitlemek.

Filtreleme: Gelen verilerin son 10 karesinin ortalamasını (Moving Average) almak.

Virajda Şeritten Çıkma

Robotun virajı geç fark etmesi veya hızlı girmesi.

Dinamik Hız Kontrolü: Hata değeri arttıkça (viraj keskinleştikçe) lineer hızı otomatik olarak düşüren bir algoritma kullanmak.

### 5. Sonuç

Bu projede, görüntü işleme teknikleri ve ROS2 mimarisi kullanılarak temel seviyede otonom sürüş yeteneği kazandırılmıştır. Geliştirilen sistem, şeritleri  takip edebilmekte ve belirlenmiş nesnelere doğru tepki verebilmektedir. Modüler yapı sayesinde sistem gelecekte daha da geliştirilebilecektir.
