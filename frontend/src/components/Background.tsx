export default function Background() {
  return (
    <>
      <div className="fixed inset-0 bg-gradient-to-br from-stone-50 via-amber-50/60 to-orange-50/80 -z-10" />
      <div className="fixed inset-0 opacity-20 -z-10">
        <div className="absolute top-20 left-10 w-72 h-72 bg-chef-200 rounded-full mix-blend-multiply blur-2xl animate-float" />
        <div className="absolute top-40 right-10 w-96 h-96 bg-chef-100 rounded-full mix-blend-multiply blur-2xl animate-float-delayed" />
        <div className="absolute bottom-20 left-1/3 w-80 h-80 bg-stone-200 rounded-full mix-blend-multiply blur-2xl animate-float" />
      </div>
    </>
  );
}