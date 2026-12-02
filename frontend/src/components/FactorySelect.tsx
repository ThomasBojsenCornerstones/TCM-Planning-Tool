import * as Select from "@radix-ui/react-select";
import { useTranslation } from "react-i18next";
import { useFactory } from "../state/factory";

export function FactorySelect() {
  const { t } = useTranslation();
  const { factories, factoryId, setFactoryId } = useFactory();
  return (
    <Select.Root value={factoryId ?? undefined} onValueChange={setFactoryId}>
      <Select.Trigger className="select__trigger" aria-label={t("header.factory")} data-testid="factory-select">
        <Select.Value placeholder={t("header.chooseFactory")} />
        <Select.Icon aria-hidden>▾</Select.Icon>
      </Select.Trigger>
      <Select.Portal>
        <Select.Content className="select__content" position="popper" sideOffset={4}>
          <Select.Viewport>
            {factories.map((f) => (
              <Select.Item key={f.id} value={f.id} className="select__item">
                <Select.ItemIndicator className="select__indicator">✓</Select.ItemIndicator>
                <Select.ItemText>{f.name_da}</Select.ItemText>
              </Select.Item>
            ))}
          </Select.Viewport>
        </Select.Content>
      </Select.Portal>
    </Select.Root>
  );
}
