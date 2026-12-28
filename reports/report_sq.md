<!--
Raporti akademik (shqip, IMRaD, Word). Source of Gazmend_Halili_Potenciali_Diellor_Gjilan.docx: edit here, then
    uv run python scripts/build_report_sq.py
@fig:x, @tbl:x and @sec:x print only the number ("Figura @fig:x"). Citations are typed (APA 7); the list is at the
end. Numbers are checked against data/processed/*_summary.json by tests/test_report_sq.py.
-->

# Abstrakti {.unnumbered}

Ky punim vlerëson sa energji elektrike prodhon një sistem fotovoltaik në çatinë e një shtëpie në Gjilan (42.46° V,
21.47° L) dhe si duhet të vendosen panelet që prodhimi të jetë sa më i madh. U përdorën 19 vite (2005–2023) të dhënash
orare të rrezatimit satelitor nga PVGIS dhe të motit nga ERA5. Energjia vjetore u shpreh si funksion i pjerrësisë së
panelit, $E(\beta) = A\cos\beta + B\sin\beta + C$, dhe u studiua përmes derivateve: monotonia, ekstremet, konkaviteti dhe
pikat e infleksionit. Pozicioni i diellit u llogarit me funksione trigonometrike, lindja e diellit me metodën e Njutonit
dhe energjia me integrim numerik; katrorët më të vegjël, probabiliteti dhe seria gjeometrike plotësuan analizën.
Funksioni është rritës nga 0° deri në 29.5°, zbritës nga 29.5° deri në 90° dhe konkav në tërë bashkësinë e përkufizimit,
prandaj ka vetëm një maksimum. Llogaritja me të dhënat orare e vendos pjerrësinë më të mirë në 30° nga jugu, me 10.4 % më
shumë energji se një panel horizontal, dhe çdo çati nga jugu me pjerrësi 22°–40° humb më pak se 1 %. Një sistem 5 kWp në
çati prodhon rreth 6,500 kWh në vit. Për panele në 35° me ajrosje të lirë vlerësimi është 6,700 kWh, 2.2 % mbi vlerën
zyrtare të PVGIS. Investimi kthehet për 6.85 vjet me matje neto dhe për 7.53 vjet me faturim neto. Modeli linear shpjegon
83 % të variacionit të energjisë ditore në një vit të papërdorur, kurse 21 % e ditëve janë të këqija, kryesisht në dimër.
Përfundimi praktik është se drejtimi nga jugu ka më shumë rëndësi se këndi i saktë.

**Fjalët kyçe:** energjia diellore, sistemet fotovoltaike, pjerrësia optimale, derivati, monotonia, optimizimi, Gjilan

# Hyrje {#sec:intro}

## Konteksti {#sec:context}

Kosova e prodhon energjinë elektrike kryesisht nga linjiti. Në vitin 2025 prodhimi ishte 5,298 GWh, prej të cilave
4,687 GWh, rreth 88 %, nga termocentralet, kurse kërkesa arriti 6,944 GWh (Energy Regulatory Office, 2026). Energjia
fotovoltaike zinte vetëm 0.22 % të prodhimit në vitin 2022 (Bujupi, 2023). Strategjia e energjisë synon që deri në
vitin 2031 së paku 35 % e konsumit të energjisë elektrike të mbulohet nga burimet e ripërtëritshme, me 600 MW kapacitete
të reja fotovoltaike dhe së paku 100 MW te prosumatorët, pra te konsumatorët që prodhojnë vetë energji (Ministry of
Economy, 2023). Potenciali për parqe të mëdha diellore është vlerësuar veçmas (Western Balkans Investment Framework, 2021).

Për familjet, pyetja është edhe ekonomike. Çmimi mesatar i energjisë elektrike për konsumatorët familjarë, pa TVSH, u rrit
nga 7.39 c/kWh në vitin 2024 në 8.17 c/kWh në vitin 2025 (Energy Regulatory Office, 2026). Një familje mund të instalojë
panele me fuqi deri në 7 kW, dhe që nga shtatori 2023 për to nuk kërkohet leje ndërtimi (Bujupi, 2023). Në vitin 2024 u
shqyrtuan 671 kërkesa për vetëkonsum (Energy Regulatory Office, 2025), kurse në vitin 2025 u lejuan 283 projekte (Energy
Regulatory Office, 2026). Për zonën e Gjilanit prodhimi lokal ka edhe një arsye teknike: rrjeti ka probleme me tensionin
dhe simulimet tregojnë se burimet e ripërtëritshme e përmirësojnë atë (Gjukaj et al., 2024).

## Punime të ngjashme {#sec:related}

**Pjerrësia optimale.** Për Prishtinën, Berisha et al. (2018) gjetën një pjerrësi vjetore prej 34.7° dhe 14.43 % më shumë
rrezatim se në një sipërfaqe horizontale, duke përdorur mesatare mujore. Për tri qytete të Shqipërisë, Buzra et al. (2022)
gjetën 37°–39° me një model të qiellit të kthjellët. Me një model të tillë, Golubovska et al. (2023) arritën në përfundimin
se pjerrësia më e mirë është e barabartë me gjerësinë gjeografike, pra 42° për Shkupin. Dy punimet e fundit nuk i marrin
parasysh retë.

**Gjilani.** Zeqiri (2023) vlerësoi me analiza gjeohapësinore vendndodhjet e përshtatshme për energji diellore në
rajonin e Gjilanit: 18.7 % e sipërfaqes doli shumë e përshtatshme. Punimi trajton terrenin dhe jo një çati të vetme.

**Të dhënat dhe modelet.** Të dhënat satelitore të rrezatimit janë krahasuar me 313 stacione në Evropë, me gabim mesatar
sistematik prej 0.68 W/m² (Urraca et al., 2017); versioni SARAH-3, që përdoret këtu, përshkruhet te Pfeifroth et al. (2024).
Olšan et al. (2018) e krahasuan PVGIS-in me një sistem real në Pragë: dallimi vjetor ishte rreth 6 %, kurse në muaj të
veçantë kalonte 30 %. Manni et al. (2023) tregojnë se asnjë model i vetëm i qiellit nuk është më i miri kudo.

**Boshllëku.** Asnjë nga punimet e lexuara nuk i bashkon për një çati familjare në Gjilan të dhënat orare, temperaturën e
qelizës, orientimin dhe kthimin e investimit. Asnjëri prej tyre nuk e studion as energjinë vjetore si funksion të
pjerrësisë, me të gjitha vetitë që dalin nga derivati. Ky punim i trajton të dyja.

## Pyetja kërkimore {#sec:question}

*Sa energji elektrike prodhojnë në vit panelet diellore në një shtëpi në Gjilan dhe si duhet të vendosen që prodhimi të
jetë maksimal?*

Pyetja ndahet në katër nënpyetje:

1. Si ndryshon energjia vjetore me pjerrësinë e panelit: ku rritet, ku zvogëlohet dhe ku është maksimale?
2. Sa ndikojnë drejtimi i çatisë dhe temperatura e panelit?
3. A mund të parashikohet energjia e një dite nga moti dhe sa shpesh ndodhin ditët e këqija?
4. Për sa vjet kthehet investimi?

Nënpyetja e parë është tema kryesore. Përgjigjja e saj del nga derivati i parë dhe i dytë i një funksioni të vetëm.

## Fushëveprimi dhe struktura {#sec:scope}

Sistemi bazë ka fuqi 5 kWp (fuqia maksimale në 1000 W/m²), humbje 14 %, drejtim nga jugu dhe koeficient reflektimi të
tokës (albedo) 0.2. Punimi nuk trajton hijet nga pemët dhe ndërtesat, bateritë dhe konsumin e një familjeje të caktuar.
Numrat shkruhen me pikë dhjetore dhe me presje për mijëshet, si në figura; mbishkrimet brenda figurave janë në anglisht.

Punimi ndjek strukturën IMRaD: hyrja, metodat, rezultatet dhe diskutimi (Sollaci & Pereira, 2004). Kapitulli @sec:methods
jep formulat, kapitulli @sec:results rezultatet dhe kapitulli @sec:discussion kuptimin e tyre.

# Metodologjia {#sec:methods}

## Të dhënat dhe pastrimi {#sec:data}

U përdorën dy burime, secili me 166,536 vlera orare për periudhën 2005–2023 (Tabela @tbl:data).

| Burimi | Përmbajtja | Roli |
|-------------------------|--------------------------------------------------|------------------------|
| PVGIS 5.3 (SARAH-3) | rrezatimi direkt, difuz dhe global mbi rrafshin horizontal, lartësia e diellit, temperatura, era | hyrje |
| PVGIS, rrafsh 35° nga jugu, dhe PVcalc | rrezatimi mbi panel dhe prodhimi vjetor zyrtar | vetëm për krahasim |
| ERA5 përmes Open-Meteo | retë, temperatura, lagështia, era | hyrje për regresionin |

: Burimet e të dhënave. {#tbl:data}

PVGIS është shërbim i Bashkimit Evropian (European Commission, Joint Research Centre, 2024; Huld et al., 2012) dhe rrezatimin
e nxjerr nga imazhet satelitore (Pfeifroth et al., 2024). ERA5 është rianalizë globale e motit (Hersbach et al., 2020), e
marrë përmes Open-Meteo (Zippenfenig, 2023). Të dhënat u shkarkuan një herë; çdo hap tjetër punon pa internet.

**Përputhja e kohës.** PVGIS jep vlerën e çastit në minutën 10 të çdo ore UTC, kurse ERA5 mesataren e orës paraprake.
Të dyja seritë u vendosën në të njëjtin indeks orar.

**Boshllëqet.** PVGIS i ruan imazhet që mungojnë si 0. Një orë quhet e munguar kur lartësia e llogaritur e diellit kalon 5°,
por PVGIS e jep 0. Boshllëqet prej 1–2 orësh u plotësuan me interpolimin e raportit $k = \text{GHI}/g_0$, ku GHI është
rrezatimi global horizontal dhe $g_0$ rrezatimi mbi atmosferë; ky raport ndryshon ngadalë, kurse vetë rrezatimi ndjek
diellin. Boshllëqet më të gjata mbeten pa vlerë.

**Ditët e plota.** Një ditë është e plotë kur nuk i mungon asnjë orë me diell. Për statistikat përdoren vetëm ditët e plota,
që një boshllëk të mos numërohet si ditë me prodhim zero.

## Pozicioni i diellit dhe lindja {#sec:sun}

Formulat përdorin kohën diellore $t_s$, ku ora 12 është çasti kur dielli është më lart. Deklinacioni $\delta$ është
funksion sinusoidal i ditës $n$ të vitit (Cooper, 1969):

$$\delta = 23.45^\circ\,\sin\left(\frac{360^\circ}{365}\,(284 + n)\right).$$

Me këndin orar $h = 15^\circ(t_s - 12)$ dhe gjerësinë gjeografike $\varphi$, lartësia e diellit $\alpha$ është

$$\sin\alpha = \sin\varphi\,\sin\delta + \cos\varphi\,\cos\delta\,\cos h.$$

Në mesditë $h = 0$ dhe formula thjeshtohet në $\alpha = 90^\circ - \varphi + \delta$. Kalimi nga koha diellore në kohën e
orës kërkon ekuacionin e kohës (Milne, 1921; Spencer, 1971). Llogaritjet përfundimtare përdorin algoritmin SPA me saktësi
prej ±0.0003° (Reda & Andreas, 2008); formulat e mësipërme shërbejnë për ta shpjeguar gjeometrinë.

**Lindja e diellit** është zeroja e funksionit $f(t) = \sin\alpha(t)$. Metoda e Njutonit e zëvendëson $f$ me tangjenten dhe
kalon te zeroja e saj (Strang & Herman, 2016):

$$t_{k+1} = t_k - \frac{f(t_k)}{f'(t_k)},$$

$$f'(t) = -\cos\varphi\cos\delta\,\sin h\cdot\frac{\pi}{12}.$$

Rezultati kontrollohet me formulën e saktë $\cos h_0 = -\tan\varphi\tan\delta$.

## Shpejtësia e ndryshimit {#sec:deriv}

Derivimi implicit i formulës së lartësisë sipas kohës jep shpejtësinë me të cilën ngjitet dielli:

$$\frac{d\alpha}{dt} = \frac{-\cos\varphi\cos\delta\,\sin h}{\cos\alpha}\cdot\frac{\pi}{12}.$$

Në mesditë $\sin h = 0$, prandaj derivati është zero dhe lartësia është maksimale. I njëjti arsyetim përdoret në seksionin
@sec:tilt për pjerrësinë.

Të dhënat e matura nuk kanë formulë, prandaj derivati i tyre vlerësohet me diferenca. Nga seria e Taylorit (Smith &
Minton, 2012) del se diferenca e përparme ka gabim $O(\Delta t)$, kurse diferenca qendrore $O(\Delta t^2)$:

$$f'(t) \approx \frac{f(t+\Delta t) - f(t)}{\Delta t},$$

$$f'(t) \approx \frac{f(t+\Delta t) - f(t-\Delta t)}{2\,\Delta t}.$$

I njëjti zbërthim e përafron fuqinë rreth mesditës me një parabolë (Deisenroth et al., 2020),
$P(s) \approx P_0 + P'(0)\,s + \tfrac12 P''(0)\,s^2$, ku $s$ janë orët nga mesdita.

## Rrezatimi mbi panel dhe fuqia {#sec:poa}

Drejtimi i diellit $\vec s$ dhe normalja e panelit $\vec n$ janë vektorë njësi. Prodhimi i tyre skalar është kosinusi i
këndit të rënies, $\cos\theta = \vec s\cdot\vec n$. Për një panel me pjerrësi $\beta$ dhe azimut $\gamma$ (180° = jug), me diellin
në lartësinë $\alpha$ dhe azimutin $a$:

$$\cos\theta = \sin\alpha\cos\beta + \cos\alpha\sin\beta\cos(a - \gamma).$$

Kur $\cos\theta < 0$, dielli është pas panelit dhe rrezatimi direkt merret 0. Me modelin izotropik të qiellit (Liu & Jordan,
1963), rrezatimi mbi panel $G$ është shuma e pjesës direkte, asaj difuze dhe asaj të reflektuar nga toka:

$$G = \text{DNI}\cos\theta + \text{DHI}\,\frac{1+\cos\beta}{2} + \rho\,\text{GHI}\,\frac{1-\cos\beta}{2}.$$

DNI është rrezatimi direkt normal, DHI rrezatimi difuz horizontal dhe $\rho$ albedoja. Modeli izotropik u zgjodh sepse çdo
kufizë e tij shpjegohet lehtë. Ai nuk e merr parasysh dritën më të fortë rreth diellit (Manni et al., 2023), prandaj
rezultati krahasohet edhe me modelin e Hay dhe Davies (1980).

Fuqia llogaritet me modelin PVWatts (Dobos, 2014):

$$P = P_\text{max}\,\frac{G}{1000}\,\bigl(1 + \gamma_T\,(T_\text{q} - 25)\bigr)(1 - L),$$

ku koeficienti i temperaturës është $\gamma_T$ = −0.4 %/°C dhe humbjet $L$ = 14 %.

Temperatura e qelizës $T_\text{q}$ vjen nga modeli i Faimanit (Faiman, 2008) me koeficientët e Koehl et al. (2011):

$$T_\text{q} = T_\text{ajri} + \frac{G}{U_0 + U_1 W}.$$

Ky është funksion racional i shpejtësisë së erës $W$. Kur $W \to \infty$, temperatura e qelizës i afrohet temperaturës së
ajrit, që është asimptotë horizontale.

## Energjia {#sec:energy}

Energjia është integrali i fuqisë, $E = \int P(t)\,dt$. Rregullat numerike u provuan së pari në një integral me vlerë të
njohur: rrezatimi ditor mbi atmosferë, që llogaritet saktë me Teoremën Themelore të Analizës (Strang & Herman, 2016). Me
$\omega_s$ si kënd orar të perëndimit dhe $I_0$ si rrezatim jashtë atmosferës:

$$H_0 = \frac{24}{\pi}\,I_0\bigl(\cos\varphi\cos\delta\sin\omega_s + \omega_s\sin\varphi\sin\delta\bigr).$$

Rregulli i trapezit ka gabim $O(h^2)$ dhe rregulli i Simpsonit $O(h^4)$, ku $h$ është hapi, me kusht që funksioni të jetë mjaft i
lëmuar (Smith & Minton, 2012). Energjia vjetore është mesatarja e ditëve të plota për çdo muaj, e shumëzuar me numrin e
ditëve të muajit dhe e mbledhur për 12 muaj.

## Orientimi optimal {#sec:tilt}

Ky seksion është pjesa kryesore e metodologjisë. Energjia vjetore shprehet si funksion i pjerrësisë dhe vetitë e tij
nxirren nga derivatet.

### Funksioni {.unnumbered}

Energjia vjetore është shumë me pesha e fuqisë në çdo orë, $E(\beta) = \sum_t w_t\,P(t, \beta)$. Në temperaturën e qelizës 25 °C,
fuqia është $P = K\,G$, ku $K$ është konstante. Nëse nuk merret parasysh rasti kur dielli është pas panelit, çdo kufizë e $G$
është një numër herë $\cos\beta$, $\sin\beta$ ose 1. Mbledhja e orëve e ruan këtë formë:

$$E(\beta) = A\cos\beta + B\sin\beta + C, \text{   } 0^\circ \le \beta \le 90^\circ,$$

ku konstantet janë

$$A = \sum_t w_t K\Bigl(\text{BHI} + \frac{\text{DHI}}{2} - \frac{\rho\,\text{GHI}}{2}\Bigr),$$

$$B = \sum_t w_t K\,\text{DNI}\cos\alpha\cos(a-\gamma),$$

$$C = \sum_t w_t K\Bigl(\frac{\text{DHI}}{2} + \frac{\rho\,\text{GHI}}{2}\Bigr).$$

BHI është rrezatimi direkt horizontal, $\text{BHI} = \text{DNI}\sin\alpha$. Konstantet $A$, $B$ dhe $C$ varen vetëm nga të dhënat dhe
nga drejtimi i panelit. Në vazhdim supozohet $A, B, C > 0$; kapitulli @sec:results tregon se kjo vlen për Gjilanin.

### Bashkësia e përkufizimit, vazhdueshmëria dhe shenja {.unnumbered}

Pjerrësia shkon nga 0° (çati e sheshtë) deri në 90° (mur), pra bashkësia e përkufizimit është $[0^\circ, 90^\circ]$. Funksioni
është i vazhdueshëm si shumë e sinusit, kosinusit dhe një konstanteje. Sipas Teoremës së Vajershtrasit, një funksion i
vazhdueshëm në një segment të mbyllur ka maksimum dhe minimum. Në këtë segment sinusi dhe kosinusi nuk janë negativë,
prandaj $E(\beta) \ge C > 0$: funksioni është pozitiv dhe nuk ka zero.

### Derivati i parë, pika kritike dhe monotonia {.unnumbered}

$$E'(\beta) = -A\sin\beta + B\cos\beta = 0 \iff \tan\beta^* = \frac{B}{A}.$$

Tangjenti është rritës në $[0^\circ, 90^\circ)$, prandaj e merr vlerën $B/A$ vetëm një herë: ka një pikë kritike të vetme,
$\beta^* = \arctan(B/A)$. Për shenjën e derivatit nxirret si faktor $A\cos\beta$, që është pozitiv për $\beta < 90^\circ$:

$$E'(\beta) = A\cos\beta\left(\frac{B}{A} - \tan\beta\right).$$

Prandaj $E' > 0$ për $\beta < \beta^*$ dhe $E' < 0$ për $\beta > \beta^*$. Sipas Teoremës së Lagranzhit për vlerën e mesme, për
$\beta_1 < \beta_2$ ekziston një $c$ midis tyre me

$$E(\beta_2) - E(\beta_1) = E'(c)\,(\beta_2 - \beta_1).$$

Kur derivati është pozitiv, ana e djathtë është pozitive dhe funksioni është **rritës**; kur derivati është negativ,
funksioni është **zbritës**. Pra $E$ është rritës në $(0^\circ, \beta^*)$ dhe zbritës në $(\beta^*, 90^\circ)$.

### Maksimumi dhe minimumi {.unnumbered}

Meqë $E$ rritet deri te $\beta^*$ dhe pastaj zvogëlohet, $\beta^*$ është pika e maksimumit global. Me identitetin
$A\cos\beta + B\sin\beta = R\cos(\beta - \beta^*)$, ku $R = \sqrt{A^2 + B^2}$, vlera maksimale është

$$E(\beta^*) = R + C.$$

Nuk ka pikë tjetër kritike, prandaj minimumi është në një skaj të segmentit: vlera më e vogël nga $E(0^\circ) = A + C$ dhe
$E(90^\circ) = B + C$.

### Derivati i dytë, konkaviteti dhe infleksioni {.unnumbered}

$$E''(\beta) = -A\cos\beta - B\sin\beta = -R\cos(\beta - \beta^*).$$

Sinusi dhe kosinusi nuk janë kurrë të dy zero, prandaj $E'' < 0$ në tërë segmentin dhe funksioni është **konkav**. Te
$\beta^*$ kjo është edhe prova e derivatit të dytë për maksimum. Pika e infleksionit kërkon $E'' = 0$ dhe ndryshim të shenjës;
kjo ndodh së pari te $\beta^* + 90^\circ$, jashtë bashkësisë së përkufizimit. Pra funksioni nuk ka pikë infleksioni.

Kur këndi matet në gradë, $1^\circ = \pi/180$ rad, prandaj çdo derivim sjell një faktor $\pi/180$.

### Llogaritja numerike dhe dy ndryshore {.unnumbered}

Formula nuk e merr parasysh rastin $\cos\theta < 0$. Prandaj energjia llogaritet edhe drejtpërdrejt për të gjitha orët dhe për
91 pjerrësi, kurse maksimumi gjendet me metodën e Brentit (Brent, 1973). Vetitë e mësipërme **vërtetohen** për formulën;
për llogaritjen orare ato **kontrollohen** në një rrjetë me hap 1°.

Kur ndryshon edhe azimuti $\gamma$, energjia është funksion i dy ndryshoreve. Në maksimum gradienti është zero dhe Hesiani
$H$ është negativisht i përcaktuar (Deisenroth et al., 2020):

$$\nabla E = \left(\frac{\partial E}{\partial\beta}, \frac{\partial E}{\partial\gamma}\right) = (0, 0),$$

$$\det H = E_{\beta\beta}E_{\gamma\gamma} - E_{\beta\gamma}^2 > 0, \text{   } E_{\beta\beta} < 0.$$

Pranë maksimumit kufiza e parë e Taylorit zhduket. Humbja nga një gabim i vogël $dx = (d\beta, d\gamma)$ është
$dE \approx \tfrac12\,dx^\top H\,dx$.

## Parashikimi dhe ditët e këqija {#sec:pred}

**Regresioni.** Energjia ditore $\mathbf y$ parashikohet nga retë, temperatura, lagështia, era, dita e vitit dhe energjia e
një dite të kthjellët. Rrezatimi nuk përdoret si hyrje, sepse ai pothuajse e përmban përgjigjen. Katrorët më të vegjël
minimizojnë $\lVert\mathbf y - X\mathbf b\rVert^2$; barazimi i gradientit me zero jep ekuacionet normale (Deisenroth et al.,
2020):

$$X^\top X\,\mathbf b = X^\top\mathbf y.$$

Modeli mësohet me vitet 2005–2022 dhe provohet në vitin 2023. Për krahasim përdoret pylli i rastësishëm (random forest;
Breiman, 2001), një model jolinear.

**Ditët e këqija.** Një ditë është e keqe kur prodhon më pak se 30 % të energjisë së një dite të kthjellët në të njëjtën datë.
Modeli i qiellit të kthjellët (Ineichen & Perez, 2002) ka gabim RMSE rreth 5 % (Reno et al., 2012, f. 43); këtu ai u
kalibrua për çdo muaj me percentilin e 95-të të të dhënave. Raporti ditor u përshkrua me shpërndarjen beta, kurse vazhdimi
i ditëve të këqija me një zinxhir të Markovit me dy gjendje, një qasje e përdorur edhe nga Fu et al. (2019).

## Kthimi i investimit {#sec:pay}

Vlera e një kWh varet nga ora: 9.05 c/kWh në tarifën e lartë dhe 3.88 c/kWh në tarifën e ulët, pa TVSH prej 8 %, për konsum
deri në 800 kWh në muaj (Energy Regulatory Office, 2026, f. 52). Sipas njoftimeve, çmimet nuk ndryshojnë për vitin 2026
(Ekonomia Online, 2026). Kostoja e sistemit u mor 860 € për kWp (Prishtina Insight, 2025).

Kursimet zvogëlohen çdo vit me degradimin e paneleve, $d = 0.5\ \%$ (Jordan & Kurtz, 2013), dhe skontohen me normën
$r = 5\ \%$. Me $S$ si kursim të vitit të parë, shuma e tyre pas $n$ vjetësh është seri gjeometrike me herës
$q = (1-d)/(1+r)$:

$$F(n) = \frac{S}{1+r}\cdot\frac{1-q^n}{1-q}.$$

Investimi me kosto $K_0$ kthehet kur $F(n) = K_0$. Ekuacioni zgjidhet me logaritme ose me metodën e Njutonit. Vlera
aktuale neto (NPV) është $F(25) - K_0$, kurse norma e brendshme e kthimit (IRR) është norma për të cilën NPV bëhet zero.

Krahasohen dy skema. Me **matje neto** (net metering) çdo kWh e prodhuar zëvendëson një kWh të blerë. Me **faturim neto**
(net billing), që është skema zyrtare në Kosovë (Energy Regulatory Office, 2025, f. 34), teprica paguhet më pak. Për
skemën e dytë u supozua se familja përdor vetë 40 % të energjisë dhe se teprica paguhet me 85 % të çmimit.

## Validimi dhe softueri {#sec:valid}

Çdo metodë u krahasua me një referencë të pavarur: formulë e saktë, librari tjetër ose të dhënat e PVGIS-it. Rrezatimi
në 35° dhe vlera zyrtare PVcalc nuk u përdorën kurrë si hyrje. Llogaritjet u bënë në Python me libraritë pvlib (Anderson
et al., 2023), SciPy (Virtanen et al., 2020) dhe scikit-learn (Pedregosa et al., 2011). Shtojca A përshkruan si përsëriten
rezultatet.

# Rezultatet {#sec:results}

## Cilësia e të dhënave {#sec:r-data}

Rregulli i seksionit @sec:data gjeti 438 orë me diell pa të dhëna, kryesisht në vitet 2008–2009. Prej tyre 256 u plotësuan dhe
182 mbetën pa vlerë (Figura @fig:quality). Nga 6,939 ditë, 6,913 janë të plota. Boshllëqet prekin vetëm rreth 0.5 % të energjisë
vjetore. Pas përputhjes së kohës, korrelacioni i rrezatimit të PVGIS-it me atë të ERA5 është 0.939.

![Boshllëqet në të dhënat e PVGIS-it: orët e ruajtura si 0 sipas viteve, një ditë pa të dhëna që ERA5 e tregon me diell dhe një boshllëk njëorësh i plotësuar.](figures/fig09_data_quality.png){#fig:quality width=88%}

## Saktësia e metodave numerike {#sec:r-num}

Tabela @tbl:valid përmbledh krahasimet me referencat e pavarura.

| Madhësia | Rezultati | Referenca | Përputhja |
|--------------------------------|----------------------|--------------------------|-----------------|
| Lartësia në mesditë, 21 qershor / 21 dhjetor | 70.99° / 24.09° | $90^\circ - \varphi + \delta$ | e saktë |
| Lartësia e diellit, formula e lëndës | të gjitha orët me diell | algoritmi SPA | 0.32° mesatarisht |
| Lindja e diellit, 21 qershor (Njuton) | 4.441 h | formula e saktë | nën 10⁻⁹ h |
| Rrezatimi ditor $H_0$, 21 qershor | 11,640 Wh/m² | kuadratura SciPy | të gjitha shifrat |
| Katrorët më të vegjël | ekuacionet normale | scikit-learn | 10⁻¹² kWh |
| Pjerrësia më e mirë | formula 29.5° | llogaritja orare 30° | 0.5° |

: Kontrolli i metodave me referenca të pavarura. {#tbl:valid}

**Metoda e Njutonit.** Nga $t_0 = 6$ h, metoda e gjen lindjen e 21 qershorit në 3 hapa: gabimi bie 1.6 → 0.04 → 10⁻⁴ → 6·10⁻¹⁰ h
(Figura @fig:newton). Numri i shifrave të sakta afërsisht dyfishohet në çdo hap. Përgjysmimi i intervalit do të kërkonte
rreth 32 hapa.

![Metoda e Njutonit për lindjen e diellit: gabimi në çdo hap dhe krahasimi me përgjysmimin e intervalit.](figures/fig06_newton_convergence.png){#fig:newton width=100%}

**Diferencat.** Rendet e matura të gabimit janë 0.99 për diferencën e përparme dhe 1.98 për atë qendrore, siç parashikon
seria e Taylorit (Figura @fig:diff).

![Derivatet: lartësia e diellit dhe shpejtësia e saj, gabimi i diferencave sipas hapit dhe ndryshimet e fuqisë gjatë ditës.](figures/fig08_derivatives.png){#fig:diff width=78%}

**Integrimi.** Për integralin e saktë rendet janë 2.00 për trapezin dhe 4.00 për Simpsonin. Në lakoren reale të fuqisë ato
prishen, sepse lakorja ka thyerje (Figura @fig:integ). Megjithatë, gabimi i trapezit me hap një orë është vetëm 0.05 %, prandaj ai
mjafton për energjinë ditore.

![Gabimi i rregullave të integrimit sipas hapit: rasti i saktë dhe një lakore reale e fuqisë.](figures/fig12_integration_error.png){#fig:integ width=100%}

**Taylori rreth mesditës.** Më 21 qershor $P_0$ = 4,192 W dhe $P''(0) = -296$ W/h². Parabola mbetet brenda 1 % të lakores për
±2.5 orë dhe sipërfaqja e saj jep 91 % të energjisë së ditës (Figura @fig:taylor).

![Fuqia rreth mesditës dhe parabola e Taylorit, gabimi sipas orëve nga mesdita dhe pjesa e energjisë ditore që jep parabola.](figures/fig22_taylor_noon.png){#fig:taylor width=100%}

## Energjia vjetore dhe temperatura {#sec:r-energy}

Paneli i pjerrët fiton në dimër dhe humb pak në verë. Në një ditë të kthjellët dhjetori paneli në 35° mbledh 18.4 kWh kundrejt
8.7 kWh të panelit horizontal, kurse në një ditë të kthjellët qershori 32.7 kundrejt 35.5 kWh (Figura @fig:poa).

![Këndi i rënies dhe rrezatimi mbi panelin horizontal dhe mbi atë në 35°, në ditë të kthjellëta të qershorit dhe dhjetorit.](figures/fig10_incidence_poa.png){#fig:poa width=88%}

Sistemi 5 kWp në 35° prodhon **6,977 kWh** në vit kur qeliza merret në 25 °C. Me temperaturën e llogaritur prodhimi është
**6,700 kWh** për panele me ajrosje të lirë (−4.0 %) dhe **6,478 kWh** për panele mbi çati (−7.1 %), që ftohen më pak (Figura @fig:temp).
Një ngrohje e ajrit me 1 °C e ul prodhimin vjetor me 28 kWh.

![Temperatura e qelizës: një ditë e nxehtë gushti, ndikimi i erës dhe humbja sipas muajve.](figures/fig19_temperature.png){#fig:temp width=100%}

## Pjerrësia dhe drejtimi optimal {#sec:r-tilt}

Ky është rezultati kryesor. Metoda është në seksionin @sec:tilt.

### Studimi i funksionit {.unnumbered}

Për Gjilanin, 5 kWp nga jugu dhe qelizë në 25 °C, konstantet janë $A = \text{4,385}$, $B = \text{2,478}$ dhe $C = \text{1,953}$ kWh, të gjitha
pozitive. Prandaj

$$E(\beta) = \text{4,385}\cos\beta + \text{2,478}\sin\beta + \text{1,953}\ \text{ kWh},$$

$$\beta^* = \arctan\frac{\text{2,478}}{\text{4,385}} = 29.5^\circ.$$

Tabela @tbl:signs jep shenjat e derivateve, kurse Figura @fig:study tregon funksionin me dy derivatet e tij.

| $\beta$ | 0° | (0°, 29.5°) | 29.5° | (29.5°, 90°) | 90° |
|:-------------|:---------:|:-------------:|:--------------:|:-------------:|:--------------:|
| $E'$ (kWh/°) | +43.2 | + | 0 | − | −76.5 |
| $E''$ (kWh/°²) | −1.34 | − | −1.53 | − | −0.75 |
| $E$ (kWh) | 6,338 | rritës | 6,990 (maks.) | zbritës | 4,430 (min.) |

: Tabela e shenjave e funksionit $E(\beta)$. Derivatet janë për një gradë. {#tbl:signs}

![Energjia vjetore $E$ dhe derivatet $E'$ dhe $E''$ sipas pjerrësisë: formula (vijë e plotë) dhe llogaritja orare (vijë e ndërprerë). $E$ rritet ku $E'$ është pozitiv, ka maksimum ku $E'$ është zero dhe zvogëlohet ku $E'$ është negativ.](figures/fig23_function_study.png){#fig:study width=80%}

- **Monotonia.** $E$ është rritës në (0°, 29.5°) dhe zbritës në (29.5°, 90°). Gradët e para sjellin më së shumti: 43 kWh
  për gradë në fillim.
- **Maksimumi.** $E(29.5°) = R + C = \text{5,037} + \text{1,953} = \text{6,990}$ kWh. Është maksimum global, sepse pika kritike është e vetme.
- **Minimumi.** Në skaje $E(0°) = \text{6,338}$ dhe $E(90°) = \text{4,430}$ kWh. Minimumi global është te 90°, pra te paneli në mur.
- **Konkaviteti.** $E'' < 0$ kudo: funksioni është konkav. $E''$ bëhet zero së pari te 119.5°, jashtë bashkësisë së
  përkufizimit, prandaj nuk ka pikë infleksioni.
- **Zerot.** Nuk ka. Zerot e formulës janë te −83.3° dhe 142.3°, jashtë bashkësisë së përkufizimit.

### Formula dhe të dhënat orare {.unnumbered}

Llogaritja me të gjitha orët e jep maksimumin te **30°** me **6,996 kWh**, 10.4 % më shumë se paneli horizontal. Dallimi prej gjysmë
grade vjen nga orët me diellin pas panelit (7.7 % e orëve me diell), të cilat formula nuk i merr parasysh. Në rrjetën me hap
1° edhe kjo lakore është rritëse deri te maksimumi, pastaj zbritëse deri në 4,540 kWh te 90°, dhe konkave.

Maksimumi është shumë i sheshtë: çdo pjerrësi nga 21° deri në 39° është brenda 1 % të vlerës më të mirë. Një panel më i
pjerrët se rreth 59–60° prodhon më pak se një panel horizontal. Pjerrësia më e mirë për një muaj të vetëm shkon nga 61° në
dhjetor deri në 8° në qershor (Figura @fig:tilt), por ndryshimi i pjerrësisë dy herë në vit fiton vetëm rreth 3 %.

![Energjia vjetore sipas pjerrësisë, derivati i saj dhe pjerrësia më e mirë për çdo muaj.](figures/fig14_tilt_optimization.png){#fig:tilt width=100%}

### Pjerrësia dhe drejtimi së bashku {.unnumbered}

Me temperaturën e përfshirë dhe me panele me ajrosje të lirë, orientimi më i mirë është **30.2° pjerrësi dhe 179.6° azimut**, praktikisht
nga jugu, me 6,716 kWh (Figura @fig:orient). Aty gradienti është pothuajse zero dhe $H \approx \operatorname{diag}(-1.37, -0.37)$ kWh/°². Të dy
elementet e diagonales janë negative dhe $\det H > 0$, prandaj pika është maksimum. Rrotullimi i panelit me 2° kushton afërsisht sa
ndryshimi i pjerrësisë me 1°, kurse një gabim prej 5° në pjerrësi kushton vetëm 17 kWh në vit.

| Drejtimi i çatisë | Humbja kundrejt orientimit më të mirë |
|--------------------------------------|----------------------------------------|
| Jug, pjerrësi 22°–40° | nën 1 % |
| Juglindje ose jugperëndim | rreth 4 % |
| Çati e sheshtë | 8.9 % |
| Lindje ose perëndim | 11–15 % |
| Gjysma veriore | 20–33 % |

: Humbja e energjisë vjetore sipas drejtimit të çatisë. {#tbl:roofs}

![Energjia vjetore për çdo pjerrësi dhe azimut, zona rreth maksimumit dhe pjerrësia më e mirë për çdo drejtim.](figures/fig20_orientation.png){#fig:orient width=100%}

## Parashikimi ditor dhe ditët e këqija {#sec:r-pred}

Në vitin 2023, të cilin modeli nuk e kishte parë, regresioni linear arriti **R² 0.83** dhe gabim RMSE 4.0 kWh, me mesatare ditore
18.9 kWh (Figura @fig:reg). Pylli i rastësishëm ishte vetëm pak më i mirë (R² 0.84) dhe u përshtat tepër me të dhënat e mësimit
(R² 0.93).

![Energjia ditore e parashikuar kundrejt asaj të llogaritur në vitin 2023, mbetjet dhe kontributi i çdo ndryshoreje.](figures/fig15_regression.png){#fig:reg width=100%}

Gjatë vitit **21 %** e ditëve janë të këqija: 47 % në janar dhe 45 % në dhjetor, por vetëm 2–4 % nga qershori deri në gusht
(Figura @fig:bad). Ditët e këqija vijnë në seri. Nga tetori deri në mars, probabiliteti i një dite të keqe pas një dite të keqe është 0.54,
kundrejt 0.34 pa këtë kusht. Seria më e gjatë e një dimri tipik zgjat 8–9 ditë.

![Probabiliteti i një dite të keqe sipas muajve dhe gjatësia e serive: të dhënat, zinxhiri i Markovit dhe ditët e pavarura.](figures/fig18_bad_days.png){#fig:bad width=100%}

## Kthimi i investimit {#sec:r-pay}

Sistemi 5 kWp mbi çati, në 30° nga jugu, kushton 4,300 € dhe prodhon 6,493 kWh në vit. Vetëm 2.0 % e energjisë bie në orët me
tarifë të ulët, prandaj me matje neto një kWh vlen 9.66 c, me TVSH.

| | Matje neto | Faturim neto |
|----------------------------------------|----------------------|----------------------|
| Kursimi në vitin e parë | 627 € | 571 € |
| Kthimi i thjeshtë | **6.85 vjet** | **7.53 vjet** |
| Kthimi i skontuar (5 %) | **8.79 vjet** | **9.94 vjet** |
| NPV për 25 vjet | 4,135 € | 3,376 € |
| IRR | 13.6 % | 12.1 % |

: Kthimi i investimit sipas dy skemave. Faturimi neto supozon 40 % vetëkonsum dhe pagesë të tepricës me 85 % të çmimit. {#tbl:pay}

Një kWh nga panelet kushton 4.93 c gjatë 25 vjetëve. Figura @fig:pay tregon rrjedhën e parasë dhe varësinë nga çmimi dhe kostoja.

![Rrjedha e skontuar e parasë me matje neto, kthimi sipas çmimit dhe kostos, dhe kthimi sipas drejtimit të çatisë.](figures/fig21_payback.png){#fig:pay width=100%}

## Krahasimi me PVGIS {#sec:r-pvgis}

Vlera zyrtare PVcalc për 35° është 6,554 kWh. Vlerësimi ynë në 25 °C është 6.5 % më i lartë, kurse ai me temperaturë vetëm 2.2 % më i lartë
(Figura @fig:pvgis). Rrezatimi ynë vjetor mbi panel, 1,619 kWh/m², është 4.0 % më i vogël se ai i PVGIS-it, 1,686 kWh/m². Energjitë ditore
përputhen me korrelacion 0.990.

![Energjia vjetore sipas viteve dhe hapat që e shpjegojnë dallimin nga PVcalc.](figures/fig13_yearly_energy.png){#fig:pvgis width=100%}

# Diskutimi {#sec:discussion}

## Përgjigjja për familjet {#sec:d-home}

Një familje në Gjilan mund të presë rreth 6,500 kWh në vit nga një sistem 5 kWp, pra rreth 1,300 kWh për çdo kWp. Çatia nga jugu është
më e mira, por çatitë nga juglindja dhe jugperëndimi humbin vetëm rreth 4 %. Për një çati të zakonshme nga jugu nuk ia vlen të paguhet një
konstruksion i veçantë vetëm për të arritur saktësisht 30°.

Skema e pagesës ndikon te kthimi më shumë se këndi. Skema zyrtare është faturimi neto (Energy Regulatory Office, 2025), prandaj vlera
më reale është 7.53 vjet, ose 9.94 vjet me skontim. Vlera prej 6.85 vjetësh vlen vetëm nëse çdo kWh zëvendëson një kWh të blerë. Kush e përdor
energjinë gjatë ditës i afrohet vlerës prej 6.85 vjetësh. Në dimër rrjeti mbetet i domosdoshëm, sepse seritë e ditëve të këqija zgjasin më shumë se
sa mund të mbulojë një bateri shtëpiake.

## Pse rezultatet dallojnë nga PVGIS {#sec:d-pvgis}

Dallimi ka dy shkaqe me kahe të kundërta. Qielli izotropik e shpërndan njëtrajtësisht dritën rreth diellit dhe jep rreth 4 % më pak rrezatim
mbi panel; kjo është dobësi e njohur e modelit (Manni et al., 2023). Me modelin Hay–Davies dallimi bie në 1.1 %. Nga ana tjetër, PVGIS zbret
humbje që humbjet tona të pandryshueshme prej 14 % (Dobos, 2014) nuk i përmbajnë veçmas: reflektimin në kënde të pjerrëta, dritën e dobët dhe spektrin. Pas
zbritjes së temperaturës, këto humbje janë pothuajse të njëjta në çdo muaj, nga 5.6 % deri në 6.8 %.

As PVGIS nuk është e vërteta e matur. Për një sistem real në Pragë dallimi i tij ishte rreth 6 % në vit (Olšan et al., 2018). Dallimi ynë
prej 2.2 % nga PVGIS është pra më i vogël se pasiguria e vetë referencës.

## Krahasimi me punime të tjera {#sec:d-studies}

| Burimi | Vendi dhe metoda | Rezultati i tyre | Ky punim |
|----------------------------|--------------------------------|----------------------|----------------------|
| Global Solar Atlas, te Zeqiri (2023, f. 21) | Gjilan, model | 1,342.5 kWh/kWp, 34° | 1,340 kWh/kWp (35°), 30° |
| Berisha et al. (2018) | Prishtinë, mesatare mujore | 34.7°, +14.43 % | 30°, +10.4 % |
| Buzra et al. (2022) | Shqipëri, qiell i kthjellët | 37°–39°, +21–23 % | 39°, +23 % (qiell i kthjellët) |
| Golubovska et al. (2023) | Shkup, qiell i kthjellët | 42° | 39° (qiell i kthjellët) |
| Bujupi (2023) | gjashtë impiante në Kosovë, 2022 | rreth 1,379 kWh/kW | 1,340 kWh/kWp |

: Krahasimi me punime të tjera. {#tbl:studies}

**Prodhimi.** Vlera jonë pothuajse përputhet me atë të Global Solar Atlas. Edhe atlasi është model dhe jo matje, prandaj kjo tregon
përputhje midis modeleve, jo saktësi të provuar. Gjashtë impiantet në Kosovë prodhuan në vitin 2022 afërsisht aq sa parashikon modeli,
por ato janë në vende të tjera dhe të dhënat janë për një vit të vetëm. Për parqet e planifikuara, Western Balkans Investment
Framework (2021, f. 31) supozon faktor kapaciteti rreth 16 %, afër vlerës 15.75 % të këtyre impianteve (Bujupi, 2023).

**Pjerrësia.** Dallimi nga Prishtina, 34.7° kundrejt 30°, nuk vjen nga vendndodhja, sepse qytetet janë afër njëri-tjetrit. Shkaku kryesor është
pjesa e dritës difuze: formula mujore e Berisha et al. (2018) jep më pak dritë difuze se të dhënat e PVGIS-it, dhe më shumë dritë direkte
favorizon një panel më të pjerrët. Në gjuhën e funksionit $E(\beta)$, drita direkte e rrit raportin $B/A$ dhe bashkë me të $\beta^*$. E njëjta gjë shihet te
qielli i kthjellët: pa re edhe të dhënat tona japin 39°, brenda kufijve të Buzra et al. (2022). Në praktikë dallimi është i vogël, sepse
35° humb vetëm 0.3 % kundrejt 30°.

## Çfarë tregoi matematika {#sec:d-math}

**Derivati e përshkruan tërë funksionin.** Shenja e $E'$ tregon ku ia vlen të shtohet pjerrësia, zeroja e tij jep këndin më të mirë dhe
$E'' < 0$ garanton se ky kënd është maksimum i vetëm. Tri konstante, $A$, $B$ dhe $C$, përmbledhin 19 vite të dhënash orare.

**Maksimumi është i sheshtë.** Te $\beta^*$ derivati është zero, prandaj humbja rritet me katrorin e gabimit. Kjo është arsyeja matematikore e
këshillës praktike: disa gradë gabim pothuajse nuk ndihen, kurse një drejtim krejt i gabuar ndihet.

**Metodat numerike kërkojnë funksione të lëmuara.** Simpsoni e humb përparësinë dhe polinomi i Taylorit nuk e ndjek perëndimin, sepse
lakorja e fuqisë ka thyerje aty ku dielli lind ose del para panelit.

## Kufizimet {#sec:d-limits}

- **Të dhënat janë të modeluara.** Rrezatimi vjen nga satelitët. Krahasimi evropian i Urraca et al. (2017) nuk ka asnjë stacion në
  Ballkan, dhe nuk u gjetën matje pranë Gjilanit.
- **Modeli fizik.** Qielli është izotropik, humbjet prej 14 % janë supozim, nuk ka humbje të veçantë të inverterit dhe hijet nuk llogariten.
- **Vetitë e funksionit** vërtetohen për formulën, në 25 °C. Për llogaritjen orare ato janë kontrolluar vetëm në rrjetën me hap 1°.
- **Statistika.** Regresioni u provua në një vit të vetëm, dhe zinxhiri i Markovit i nënvlerëson seritë e gjata të dimrit.
- **Ekonomia.** Kostoja e sistemit vjen nga një artikull i vetëm. Norma e skontimit, jetëgjatësia prej 25 vjetësh, vetëkonsumi dhe çmimi i
  tepricës janë supozime. Mirëmbajtja dhe financimi nuk janë përfshirë.

## Puna e ardhshme {#sec:d-future}

Hapi më i vlefshëm do të ishte krahasimi me një sistem të matur në një çati në Gjilan. Modeli i qiellit mund të zëvendësohet me një
model anizotropik, kurse faturimi neto mund të llogaritet me konsumin real orar të një familjeje. Llogaritja mund të shtrihet edhe në një hartë të
çative të qytetit, siç rekomandon Zeqiri (2023).

# Përfundimi {#sec:conclusion}

Një sistem 5 kWp në një çati në Gjilan prodhon rreth **6,500 kWh** në vit dhe duhet të vendoset **nga jugu me pjerrësi rreth 30°**. Kjo
përgjigje del nga studimi i një funksioni të vetëm: energjia vjetore është rritëse deri në 29.5°, zbritëse më pas dhe konkave në tërë
bashkësinë e përkufizimit, prandaj ka saktësisht një maksimum. Llogaritja me 19 vite të dhënash orare e konfirmon atë te 30°, me 10.4 % më
shumë energji se një panel horizontal.

Maksimumi është aq i sheshtë sa çdo çati nga jugu me pjerrësi 22°–40° humb më pak se 1 %. Temperatura ul prodhimin mbi çati me 7.1 %, një në pesë
ditë është e keqe dhe investimi kthehet për 6.85 vjet me matje neto ose për 7.53 vjet me faturim neto. Mësimi kryesor është se derivati jep më
shumë se këndin më të mirë: ai tregon si sillet funksioni kudo dhe sa pak kushton një gabim i vogël.

# Shtojca A. Riprodhueshmëria {.unnumbered}

Numrat vijnë nga të dhënat e ruajtura dhe nga paketa Python e projektit. Pas shkarkimit të parë nuk duhet internet.

```bash
uv sync                                    # libraritë
uv run python -m solar_gjilan.download     # të dhënat, vetëm një herë
uv run python -m solar_gjilan.clean        # pastrimi
uv run python -m solar_gjilan.energy       # energjia vjetore
uv run python -m solar_gjilan.optimize     # pjerrësia; po ashtu: model,
                                           # probability, temperature,
                                           # orientation, payback, taylor
uv run python scripts/make_figures.py      # figurat
uv run python scripts/build_report_sq.py   # ky raport
uv run pytest                              # testet
PYTHONPATH=src uv run streamlit run app/Home.py   # aplikacioni
```

Numrat kryesorë të këtij raporti krahasohen automatikisht me rezultatet e llogaritura nga `tests/test_report_sq.py`.

# Shtojca B. Lidhja me programin e lëndës {.unnumbered}

| Java | Tema | Metoda | Rezultati |
|---------------------|--------------------------------------------------|-------------|-------------|
| 1 | funksionet trigonometrike, racionale dhe logaritmike | @sec:sun, @sec:poa, @sec:pay | @sec:r-num, @sec:r-energy |
| 2–3 | limitet, asimptotat, vazhdueshmëria | @sec:poa, @sec:tilt | @sec:r-energy, @sec:r-tilt |
| 4–5 | derivatet, rregulli i zinxhirit, derivimi implicit, teorema e vlerës së mesme | @sec:deriv, @sec:tilt | @sec:r-num, @sec:r-tilt |
| 6 | metoda e Njutonit, ekstremet, konkaviteti | @sec:sun, @sec:tilt | @sec:r-num, @sec:r-tilt |
| 7 | studimi i funksionit, optimizimi | @sec:tilt | @sec:r-tilt |
| 8–9 | integralet, Teorema Themelore, integrimi numerik, seritë | @sec:energy, @sec:pay | @sec:r-num, @sec:r-pay |
| Rezultat i të nxënit | zbërthimi në seri të Taylorit | @sec:deriv, @sec:tilt | @sec:r-num, @sec:r-tilt |
| Ligjërata e parë | vektorët, regresioni, probabiliteti | @sec:poa, @sec:pred | @sec:r-energy, @sec:r-pred |

: Temat e lëndës dhe seksionet ku përdoren. {#tbl:weeks}

# Literatura {.unnumbered}

::: {custom-style="Bibliografia"}

Anderson, K. S., Hansen, C. W., Holmgren, W. F., Jensen, A. R., Mikofski, M. A., & Driesse, A. (2023). pvlib python: 2023 project update. *Journal of Open Source Software*, *8*(92), Article 5994. <https://doi.org/10.21105/joss.05994>

Berisha, X., Zeqiri, A., & Meha, D. (2018). Determining the optimum tilt angles to maximize the incident solar radiation: Case of study Pristina. *International Journal of Renewable Energy Development*, *7*(2), 123–130. <https://doi.org/10.14710/ijred.7.2.123-130>

Breiman, L. (2001). Random forests. *Machine Learning*, *45*(1), 5–32. <https://doi.org/10.1023/A:1010933404324>

Brent, R. P. (1973). *Algorithms for minimization without derivatives*. Prentice-Hall.

Bujupi, N. (2023). *PVs sector in Kosovo*. Institute for Development Policy. <https://indep.info/wp-content/uploads/2023/09/PV_eng.pdf>

Buzra, U., Mitrushi, D., Serdari, E., Halili, D., & Muda, V. (2022). Fixed and adjusted optimal tilt angle of solar panels in three cities in Albania. *Journal of Energy Systems*, *6*(2), 153–164. <https://doi.org/10.30521/jes.952260>

Cooper, P. I. (1969). The absorption of radiation in solar stills. *Solar Energy*, *12*(3), 333–346. <https://doi.org/10.1016/0038-092X(69)90047-4>

Deisenroth, M. P., Faisal, A. A., & Ong, C. S. (2020). *Mathematics for machine learning*. Cambridge University Press. <https://doi.org/10.1017/9781108679930>

Dobos, A. P. (2014). *PVWatts version 5 manual* (NREL/TP-6A20-62641). National Renewable Energy Laboratory. <https://doi.org/10.2172/1158421>

Ekonomia Online. (2026, May 7). *ZRRE adopted tariffs for 2026: No increase in electricity prices*. KoSSev. <https://kossev.info/en/zrre-usvojio-tarife-za-2026-godinu-bez-povecanja-cene-struje/>

Energy Regulatory Office. (2025). *Annual report 2024*. <https://www.ero-ks.org/zrre/sites/default/files/Publikimet/Raportet%20Vjetor/Annual%20Report%202024%20(1).pdf>

Energy Regulatory Office. (2026). *Annual report 2025*. <https://www.ero-ks.org/zrre/sites/default/files/Publikimet/Raportet%20Vjetor/ERO_Annual%20Report%202025%20-_0.pdf>

European Commission, Joint Research Centre. (2024). *Photovoltaic geographical information system (PVGIS)* (Version 5.3) [Web application]. <https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis_en>

Faiman, D. (2008). Assessing the outdoor operating temperature of photovoltaic modules. *Progress in Photovoltaics: Research and Applications*, *16*(4), 307–315. <https://doi.org/10.1002/pip.813>

Fu, X., Gao, F., Wu, J., Huang, R., Huang, Y., & Fei, F. (2019). A simulation approach to multi-station solar irradiance data considering temporal correlations. In *2019 IEEE Innovative Smart Grid Technologies – Asia (ISGT Asia)* (pp. 4215–4220). IEEE. <https://doi.org/10.1109/ISGT-Asia.2019.8881133>

Gjukaj, A., Shaqiri, R., Kabashi, Q., & Rexhepi, V. (2024). Renewable energy integration and distributed generation in Kosovo: Challenges and solutions for enhanced energy quality. *AIMS Energy*, *12*(3), 686–705. <https://doi.org/10.3934/energy.2024032>

Golubovska, E., Citkuseva Dimitrovska, B., & Golubovski, R. (2023). Analytical estimation of the optimal PV panel tilt based on a clear-sky irradiance model. *Journal of Energy Technology*, *16*(4), 41–53. <https://doi.org/10.18690/jet.16.4.41-53.2023>

Hay, J. E., & Davies, J. A. (1980). Calculations of the solar radiation incident on an inclined surface. In J. E. Hay & T. K. Won (Eds.), *Proceedings of the First Canadian Solar Radiation Data Workshop* (pp. 59–72). Ministry of Supply and Services, Canada.

Hersbach, H., Bell, B., Berrisford, P., Hirahara, S., Horányi, A., Muñoz-Sabater, J., Nicolas, J., Peubey, C., Radu, R., Schepers, D., Simmons, A., Soci, C., Abdalla, S., Abellan, X., Balsamo, G., Bechtold, P., Biavati, G., Bidlot, J., Bonavita, M., . . . Thépaut, J.-N. (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal Meteorological Society*, *146*(730), 1999–2049. <https://doi.org/10.1002/qj.3803>

Huld, T., Müller, R., & Gambardella, A. (2012). A new solar radiation database for estimating PV performance in Europe and Africa. *Solar Energy*, *86*(6), 1803–1815. <https://doi.org/10.1016/j.solener.2012.03.006>

Ineichen, P., & Perez, R. (2002). A new airmass independent formulation for the Linke turbidity coefficient. *Solar Energy*, *73*(3), 151–157. <https://doi.org/10.1016/S0038-092X(02)00045-2>

Jordan, D. C., & Kurtz, S. R. (2013). Photovoltaic degradation rates—An analytical review. *Progress in Photovoltaics: Research and Applications*, *21*(1), 12–29. <https://doi.org/10.1002/pip.1182>

Koehl, M., Heck, M., Wiesmeier, S., & Wirth, J. (2011). Modeling of the nominal operating cell temperature based on outdoor weathering. *Solar Energy Materials and Solar Cells*, *95*(7), 1638–1646. <https://doi.org/10.1016/j.solmat.2011.01.020>

Liu, B. Y. H., & Jordan, R. C. (1963). The long-term average performance of flat-plate solar-energy collectors. *Solar Energy*, *7*(2), 53–74. <https://doi.org/10.1016/0038-092X(63)90006-9>

Manni, M., Thorning, J. K., Jouttijärvi, S., Miettunen, K., Di Sabatino, M., & Lobaccaro, G. (2023). Horizontal-to-tilt irradiance conversion for high-latitude regions: A review and meta-analysis. *Frontiers in Built Environment*, *9*, Article 1245223. <https://doi.org/10.3389/fbuil.2023.1245223>

Milne, R. M. (1921). Note on the equation of time. *The Mathematical Gazette*, *10*(155), 372–375. <https://doi.org/10.2307/3604631>

Ministry of Economy. (2023). *Energy strategy of the Republic of Kosovo 2022–2031*. Government of the Republic of Kosovo. <https://kryeministri.rks-gov.net/wp-content/uploads/2023/03/Energy-Strategy-of-the-Republic-of-Kosovo-2022-2031.pdf>

Olšan, T., Soucase, B. M., & Libra, M. (2018). Comparison of predicted and real parameters of PV systems in the Czech Republic and Spain. *Agronomy Research*, *16*(S1), 1150–1158. <https://doi.org/10.15159/AR.18.033>

Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., & Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research*, *12*, 2825–2830. <https://www.jmlr.org/papers/v12/pedregosa11a.html>

Pfeifroth, U., Drücke, J., Kothe, S., Trentmann, J., Schröder, M., & Hollmann, R. (2024). SARAH-3 – satellite-based climate data records of surface solar radiation. *Earth System Science Data*, *16*(11), 5243–5265. <https://doi.org/10.5194/essd-16-5243-2024>

Prishtina Insight. (2025, July 21). *Kosovo households and businesses turn to solar energy to reduce costs*. <https://prishtinainsight.com/kosovo-households-and-businesses-turn-to-solar-energy-to-reduce-costs-mag/>

Reda, I., & Andreas, A. (2008). *Solar position algorithm for solar radiation applications* (Revised ed.; NREL/TP-560-34302). National Renewable Energy Laboratory. <https://doi.org/10.2172/15003974>

Reno, M. J., Hansen, C. W., & Stein, J. S. (2012). *Global horizontal irradiance clear sky models: Implementation and analysis* (SAND2012-2389). Sandia National Laboratories. <https://doi.org/10.2172/1039404>

Smith, R. T., & Minton, R. B. (2012). *Calculus: Early transcendental functions* (4th ed.). McGraw-Hill.

Sollaci, L. B., & Pereira, M. G. (2004). The introduction, methods, results, and discussion (IMRAD) structure: A fifty-year survey. *Journal of the Medical Library Association*, *92*(3), 364–367. <https://pmc.ncbi.nlm.nih.gov/articles/PMC442179/>

Spencer, J. W. (1971). Fourier series representation of the position of the sun. *Search*, *2*(5), 172.

Strang, G., & Herman, E. (2016). *Calculus volume 1*. OpenStax. <https://openstax.org/details/books/calculus-volume-1>

Urraca, R., Gracia-Amillo, A. M., Koubli, E., Huld, T., Trentmann, J., Riihelä, A., Lindfors, A. V., Palmer, D., Gottschalg, R., & Antonanzas-Torres, F. (2017). Extensive validation of CM SAF surface radiation products over Europe. *Remote Sensing of Environment*, *199*, 171–186. <https://doi.org/10.1016/j.rse.2017.07.013>

Virtanen, P., Gommers, R., Oliphant, T. E., Haberland, M., Reddy, T., Cournapeau, D., Burovski, E., Peterson, P., Weckesser, W., Bright, J., van der Walt, S. J., Brett, M., Wilson, J., Millman, K. J., Mayorov, N., Nelson, A. R. J., Jones, E., Kern, R., Larson, E., . . . SciPy 1.0 Contributors. (2020). SciPy 1.0: Fundamental algorithms for scientific computing in Python. *Nature Methods*, *17*(3), 261–272. <https://doi.org/10.1038/s41592-019-0686-2>

Western Balkans Investment Framework. (2021). *Assessment of the potential to deliver utility-scale dispatchable renewable power to Kosovo: Final report* (WBEC-KOS-ENE-01). <https://reskosovo.rks-gov.net/wp-content/uploads/2022/05/WBEC-KOS-ENE-01-Final-report-2021-05-17.pdf>

Zeqiri, E. (2023). *Lokacionet potenciale për energjinë diellore në rajonin e Gjilanit, nëpërmjet analizave gjeohapësinore* [Punim i diplomës master, Universiteti i Prishtinës “Hasan Prishtina”]. <https://fin.uni-pr.edu/desk/inc/media/18A2D785-FBB1-4A86-8598-A78F2B475617.pdf>

Zippenfenig, P. (2023). *Open-Meteo.com weather API* [Computer software]. Zenodo. <https://doi.org/10.5281/zenodo.7970649>
:::
