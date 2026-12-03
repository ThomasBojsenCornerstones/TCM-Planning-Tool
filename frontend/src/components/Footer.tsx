import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { api } from "../api/client";
import { formatDateTime } from "../format";
import { useFactory } from "../state/factory";

export function Footer() {
  const { t } = useTranslation();
  const { factoryId } = useFactory();
  const { data, isError } = useQuery({
    queryKey: ["status", factoryId],
    queryFn: () => api.status(factoryId!),
    enabled: !!factoryId,
    refetchInterval: 30_000,
  });
  const offline = isError || !factoryId;
  return (
    <footer className="footer" data-testid="footer">
      <div className="footer__group">
        {offline ? (
          <span>{t("footer.offline")}</span>
        ) : (
          <>
            <span>
              {t("footer.factory")} <strong>{data?.scope.name_da ?? "…"}</strong>
            </span>
            <span>
              {t("footer.ruleSet")}{" "}
              <strong>
                {data ? t("footer.ruleSetValue", { approved: data.rules_approved, total: data.rules }) : "…"}
              </strong>
            </span>
            <span>
              {t("footer.lastRun")}{" "}
              <strong>{data?.last_run ? formatDateTime(data.last_run.at) : t("footer.never")}</strong>
            </span>
          </>
        )}
      </div>
      <div className="footer__group">
        <span>
          <span className="footer__dot" data-offline={offline} aria-hidden />
          {offline ? t("footer.offline") : t("footer.online")}
        </span>
      </div>
    </footer>
  );
}
