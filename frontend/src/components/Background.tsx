export default function Background() {
  return (
    <>
      <div className="fixed inset-0 bg-gradient-to-br from-amber-50 via-orange-50 to-red-50 -z-10" />
      <div className="fixed inset-0 opacity-30 -z-10">
        <div className="absolute top-20 left-10 w-72 h-72 bg-orange-200 rounded-full mix-blend-multiply blur-xl animate-float" />
        <div className="absolute top-40 right-10 w-96 h-96 bg-amber-200 rounded-full mix-blend-multiply blur-xl animate-float-delayed" />
        <div className="absolute bottom-20 left-1/3 w-80 h-80 bg-red-100 rounded-full mix-blend-multiply blur-xl animate-float" />
      </div>
    </>
  );
}