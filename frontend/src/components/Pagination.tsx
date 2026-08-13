"use client";

type PaginationProps = {
  currentPage: number;
  totalPages: number;
  totalItems: number;
  pageSize: number;
  onPageChange: (page: number) => void;
};

export function Pagination({
  currentPage,
  totalPages,
  totalItems,
  pageSize,
  onPageChange
}: PaginationProps) {
  if (totalPages <= 1) {
    return null;
  }

  const startItem = (currentPage - 1) * pageSize + 1;
  const endItem = Math.min(currentPage * pageSize, totalItems);

  function scrollToTop() {
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function handlePageClick(page: number) {
    if (page < 1 || page > totalPages || page === currentPage) return;
    onPageChange(page);
    scrollToTop();
  }

  return (
    <nav className="pagination-wrap" aria-label="分页导航">
      <div className="pagination-info">
        共 <strong>{totalItems}</strong> 条记录 · 第 <strong>{currentPage}</strong> / {totalPages} 页 (显示 {startItem}~{endItem} 条)
      </div>
      <div className="pagination-controls">
        <button
          type="button"
          className="pagination-btn"
          disabled={currentPage <= 1}
          onClick={() => handlePageClick(currentPage - 1)}
        >
          ◀ 上一页
        </button>
        <div className="pagination-pages">
          {Array.from({ length: totalPages }, (_, i) => i + 1)
            .filter((p) => p === 1 || p === totalPages || Math.abs(p - currentPage) <= 2)
            .reduce<(number | string)[]>((acc, p, idx, arr) => {
              if (idx > 0 && p - (arr[idx - 1] as number) > 1) {
                acc.push("...");
              }
              acc.push(p);
              return acc;
            }, [])
            .map((item, index) =>
              typeof item === "number" ? (
                <button
                  key={item}
                  type="button"
                  className={`pagination-num ${item === currentPage ? "active" : ""}`}
                  onClick={() => handlePageClick(item)}
                >
                  {item}
                </button>
              ) : (
                <span key={`dots-${index}`} className="pagination-dots">
                  ...
                </span>
              )
            )}
        </div>
        <button
          type="button"
          className="pagination-btn"
          disabled={currentPage >= totalPages}
          onClick={() => handlePageClick(currentPage + 1)}
        >
          下一页 ▶
        </button>
      </div>
    </nav>
  );
}
