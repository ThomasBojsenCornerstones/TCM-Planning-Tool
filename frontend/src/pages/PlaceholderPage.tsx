import { useTranslation } from "react-i18next";
import { PageHead } from "../components/PageHead";

/** A page whose content arrives in a later milestone: title, purpose and an empty state. */
export function PlaceholderPage({ pageKey }: { pageKey: string }) {
  const { t } = useTranslation();
  return (
    <>
      <PageHead title={t(`pages.${pageKey}.title`)} lead={t(`pages.${pageKey}.lead`)} />
      <section className="empty">
        <p className="empty__title">{t(`pages.${pageKey}.emptyTitle`)}</p>
        <p className="empty__text">{t(`pages.${pageKey}.emptyText`)}</p>
      </section>
    </>
  );
}
