import Link from "next/link";

export default function Home() {
  return (
    <div className="flex flex-col min-h-screen bg-white text-slate-900 font-sans">
      {/* Header */}
      <header className="fixed w-full bg-white/80 backdrop-blur-md border-b border-slate-100 z-50">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="text-2xl font-bold text-indigo-600 tracking-tighter">
            OPIc<span className="text-slate-900">Master</span>
          </div>
          <nav className="hidden md:flex gap-8 text-sm font-medium text-slate-600">
            <Link href="#features" className="hover:text-indigo-600 transition">기능 소개</Link>
            <Link href="#pricing" className="hover:text-indigo-600 transition">요금제</Link>
            <Link href="#community" className="hover:text-indigo-600 transition">커뮤니티</Link>
          </nav>
          <div className="flex gap-4">
            <Link
              href="/login"
              className="px-5 py-2 text-sm font-semibold text-slate-600 hover:text-indigo-600 transition"
            >
              로그인
            </Link>
            <Link
              href="/signup"
              className="px-5 py-2 text-sm font-semibold text-white bg-indigo-600 rounded-full hover:bg-indigo-700 transition shadow-lg shadow-indigo-200"
            >
              무료 시작하기
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <main className="flex-grow pt-32 pb-20 px-6">
        <div className="max-w-7xl mx-auto text-center space-y-8">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-indigo-50 text-indigo-700 text-sm font-semibold mb-4">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-indigo-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-indigo-500"></span>
            </span>
            AI 면접관 Eva가 지금 대기중입니다
          </div>

          <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight leading-tight text-slate-900">
            OPIc AL, <br className="hidden md:block" />
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-indigo-600 to-violet-600">
              AI와 함께라면 2주면 충분합니다
            </span>
          </h1>

          <p className="text-xl text-slate-500 max-w-2xl mx-auto leading-relaxed">
            실제 시험장과 똑같은 환경에서 모의고사를 보고,<br />
            실시간 AI 면접관과 대화하며 입을 트세요.
          </p>

          <div className="flex flex-col sm:flex-row gap-4 justify-center pt-8">
            <Link
              href="/exam"
              className="px-8 py-4 text-lg font-bold text-white bg-slate-900 rounded-2xl hover:bg-slate-800 transition shadow-xl hover:shadow-2xl hover:-translate-y-1 duration-300"
            >
              모의고사 응시하기
            </Link>
            <Link
              href="/training"
              className="px-8 py-4 text-lg font-bold text-slate-700 bg-white border border-slate-200 rounded-2xl hover:bg-slate-50 transition shadow-lg hover:shadow-xl hover:-translate-y-1 duration-300"
            >
              AI와 프리토킹
            </Link>
          </div>

          {/* Feature Grid */}
          <div className="grid md:grid-cols-3 gap-8 mt-32 text-left">
            <FeatureCard
              icon="🎙️"
              title="실전 모의고사"
              desc="실제 시험과 동일한 UI와 타이머. 시험장의 긴장감까지 그대로 재현했습니다."
            />
            <FeatureCard
              icon="🤖"
              title="Realtime AI 면접관"
              desc="OpenAI 최신 모델이 적용된 AI가 꼬리 질문과 돌발 질문을 던집니다."
            />
            <FeatureCard
              icon="💰"
              title="보증금 배틀"
              desc="돈을 걸면 의지가 생깁니다. 목표 달성 시 100% 환급 + 상금까지!"
            />
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="bg-slate-50 border-t border-slate-200 py-12">
        <div className="max-w-7xl mx-auto px-6 text-center text-slate-400 text-sm">
          © 2025 OPIcMaster. All rights reserved.
        </div>
      </footer>
    </div>
  );
}

function FeatureCard({ icon, title, desc }: { icon: string, title: string, desc: string }) {
  return (
    <div className="p-8 rounded-3xl bg-white border border-slate-100 shadow-sm hover:shadow-md transition group">
      <div className="text-4xl mb-6 group-hover:scale-110 transition duration-300">{icon}</div>
      <h3 className="text-xl font-bold text-slate-900 mb-3">{title}</h3>
      <p className="text-slate-500 leading-relaxed">{desc}</p>
    </div>
  );
}
