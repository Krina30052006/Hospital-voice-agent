import React from "react";

export function BentoGrid({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`grid grid-cols-1 md:grid-cols-8 xl:grid-cols-12 gap-4 md:gap-5 xl:gap-6 p-4 md:p-6 xl:p-8 auto-rows-[minmax(88px,auto)] xl:auto-rows-[minmax(96px,auto)] ${className}`}
    >
      {children}
    </div>
  );
}
