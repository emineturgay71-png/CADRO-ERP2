import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { BadgeCheckIcon, BarChart3Icon, BookIcon, BookOpenIcon, CalculatorIcon, CoinsIcon, FileBarChartIcon, FileTextIcon, LandmarkIcon, PercentIcon, ReceiptIcon, ScaleIcon, StampIcon, Table2Icon } from "lucide-react"

const TURKISH_REPORTS = [
  // Yasal Defterler
  {
    title: "Yevmiye Defteri",
    description: "Türk mevzuatına uygun günlük işlem defteri",
    icon: BookIcon,
    href: "/app/tr-yevmiye-defteri",
    color: "text-blue-600",
    category: "Yasal Defterler",
  },
  {
    title: "Defter-i Kebir",
    description: "Hesap bazında büyük defter dökümü",
    icon: BookOpenIcon,
    href: "/app/tr-defteri-kebir",
    color: "text-green-600",
    category: "Yasal Defterler",
  },
  // Beyannameler
  {
    title: "KDV Beyannamesi",
    description: "Aylık KDV1 beyanname özeti",
    icon: CalculatorIcon,
    href: "/app/tr-kdv-beyannamesi",
    color: "text-purple-600",
    category: "Beyannameler",
  },
  {
    title: "Muhtasar Beyanname",
    description: "Stopaj ve tevkifat bildirimi",
    icon: ReceiptIcon,
    href: "/app/tr-muhtasar-beyanname",
    color: "text-red-600",
    category: "Beyannameler",
  },
  // Bildirim Formları (BA/BS)
  {
    title: "BA Formu",
    description: "Aylık mal ve hizmet alım bildirimi",
    icon: FileBarChartIcon,
    href: "/app/tr-ba-formu",
    color: "text-amber-600",
    category: "Bildirim Formları",
  },
  {
    title: "BS Formu",
    description: "Aylık mal ve hizmet satış bildirimi",
    icon: FileBarChartIcon,
    href: "/app/tr-bs-formu",
    color: "text-amber-600",
    category: "Bildirim Formları",
  },
  // Tevkifat
  {
    title: "KDV Tevkifatı",
    description: "KDV tevkifatına tabi fatura dökümü",
    icon: PercentIcon,
    href: "/app/tr-kdv-tevkifati",
    color: "text-rose-600",
    category: "Tevkifat",
  },
  {
    title: "Stopaj Bildirimi",
    description: "GV/KV stopajı ve tevkifat özeti",
    icon: BadgeCheckIcon,
    href: "/app/tr-stopaj-bildirimi",
    color: "text-rose-600",
    category: "Tevkifat",
  },
  // Mali Tablolar (Faz 3)
  {
    title: "Ayrıntılı Bilanço",
    description: "TDHP kod gruplu karşılaştırmalı bilanço",
    icon: ScaleIcon,
    href: "/app/tr-ayrintili-bilanco",
    color: "text-indigo-600",
    category: "Mali Tablolar",
  },
  {
    title: "Gelir Tablosu",
    description: "6 kod grubu formatında ayrıntılı gelir tablosu",
    icon: BarChart3Icon,
    href: "/app/tr-gelir-tablosu",
    color: "text-indigo-600",
    category: "Mali Tablolar",
  },
  {
    title: "Satışların Maliyeti",
    description: "62 kod grubu ve alt kırılımları",
    icon: Table2Icon,
    href: "/app/tr-satislarin-maliyeti",
    color: "text-indigo-600",
    category: "Mali Tablolar",
  },
  {
    title: "Öz Kaynak Değişim",
    description: "Sermaye, yedek ve kâr kalemleri hareketleri",
    icon: FileTextIcon,
    href: "/app/tr-oz-kaynak-degisim",
    color: "text-indigo-600",
    category: "Mali Tablolar",
  },
  {
    title: "Nakit Akış Tablosu",
    description: "SPK formatında işletme/yatırım/finansman nakit akışı",
    icon: BarChart3Icon,
    href: "/app/tr-nakit-akis",
    color: "text-indigo-600",
    category: "Mali Tablolar",
  },
  {
    title: "Mizan",
    description: "Genel geçici mizan raporu",
    icon: FileTextIcon,
    href: "/app/trial-balance",
    color: "text-orange-600",
    category: "Mali Tablolar",
  },
  // Diğer İşlemler (Faz 4)
  {
    title: "Kur Değerleme (VUK 280)",
    description: "Dövizli hesap dönem sonu değerlemesi",
    icon: CoinsIcon,
    href: "/app/tr-kur-degerleme-vuk280",
    color: "text-cyan-600",
    category: "Diğer İşlemler",
  },
  {
    title: "Yeniden Değerleme",
    description: "VUK Geçici 31/Mük.298 duran varlık değerleme",
    icon: LandmarkIcon,
    href: "/app/tr-yeniden-degerleme-vuk",
    color: "text-cyan-600",
    category: "Diğer İşlemler",
  },
  {
    title: "Adat Hesaplama",
    description: "Ortak cari hesaplarına faiz hesaplama",
    icon: CalculatorIcon,
    href: "/app/tr-adat-hesaplama",
    color: "text-cyan-600",
    category: "Diğer İşlemler",
  },
  {
    title: "Damga Vergisi",
    description: "Sözleşme ve fatura damga vergisi özeti",
    icon: StampIcon,
    href: "/app/tr-damga-vergisi",
    color: "text-cyan-600",
    category: "Diğer İşlemler",
  },
  // Vergi ve Maliyet (Faz 5)
  {
    title: "7/A - 7/B Maliyet",
    description: "Fonksiyonel ve çeşit esasına göre maliyet analizi",
    icon: Table2Icon,
    href: "/app/tr-7a-7b-maliyet",
    color: "text-emerald-600",
    category: "Vergi ve Maliyet",
  },
  {
    title: "İndirimli KV",
    description: "Yatırım teşvikli indirimli kurumlar vergisi",
    icon: LandmarkIcon,
    href: "/app/tr-indirimli-kv",
    color: "text-emerald-600",
    category: "Vergi ve Maliyet",
  },
  {
    title: "Kesin Mizan",
    description: "Dönem sonu açılış/hareket/kapanış bakiyeli mizan",
    icon: FileTextIcon,
    href: "/app/tr-kesin-mizan",
    color: "text-emerald-600",
    category: "Vergi ve Maliyet",
  },
]

export default function TurkishReports() {
  const categories = [...new Set(TURKISH_REPORTS.map(r => r.category))]

  return (
    <div className="p-6 space-y-8">
      <div>
        <h2 className="text-2xl font-bold tracking-tight">Türkiye Mali Raporları</h2>
        <p className="text-muted-foreground mt-1">
          Tek Düzen Hesap Planı (TDHP) uyumlu yasal defter, beyanname ve bildirim raporları
        </p>
      </div>

      {categories.map(category => {
        const reports = TURKISH_REPORTS.filter(r => r.category === category)
        return (
          <div key={category} className="space-y-3">
            <h3 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider">
              {category}
            </h3>
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {reports.map((report) => {
                const Icon = report.icon
                return (
                  <a
                    key={report.href}
                    href={report.href}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="block transition-transform hover:scale-[1.02]"
                  >
                    <Card className="h-full hover:shadow-md transition-shadow cursor-pointer border-l-4"
                      style={{ borderLeftColor: report.color.replace('text-', '') }}>
                      <CardHeader className="flex flex-row items-center gap-3 pb-2">
                        <Icon className={`h-5 w-5 ${report.color}`} />
                        <CardTitle className="text-base">{report.title}</CardTitle>
                      </CardHeader>
                      <CardContent>
                        <CardDescription>{report.description}</CardDescription>
                      </CardContent>
                    </Card>
                  </a>
                )
              })}
            </div>
          </div>
        )
      })}
    </div>
  )
}
