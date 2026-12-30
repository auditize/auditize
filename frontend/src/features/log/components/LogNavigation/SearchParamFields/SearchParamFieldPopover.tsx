import { Button, CloseButton, Popover } from "@mantine/core";

export function SearchParamFieldPopover({
  title,
  opened,
  isSet,
  removable = true,
  loading = false,
  focusTrap = false,
  onChange,
  onRemove,
  children,
}: {
  title: string;
  opened: boolean;
  isSet: boolean;
  removable?: boolean;
  loading?: boolean;
  focusTrap?: boolean;
  onChange: (opened: boolean) => void;
  onRemove: () => void;
  children: React.ReactNode;
}) {
  return (
    <Popover
      opened={opened}
      onChange={onChange}
      keepMounted
      // Unlike the default "activity" mode, "display-none" lets effects run
      // while the popover is closed (e.g. EntitySelector preloading the
      // ancestors of the selected entity)
      keepMountedMode="display-none"
      trapFocus={focusTrap}
      withinPortal={false}
      shadow="md"
    >
      <Popover.Target>
        <Button
          onClick={() => onChange(!opened)}
          loading={loading}
          loaderProps={{ type: "dots" }}
          rightSection={
            removable && (
              <CloseButton
                onClick={onRemove}
                component="a" // a button cannot be a child of a button
                variant="transparent"
                size="sm"
              />
            )
          }
          variant={isSet ? "light" : "outline"}
          styles={{
            section: { marginLeft: 0 },
          }}
        >
          {title}
        </Button>
      </Popover.Target>
      <Popover.Dropdown p="0">{children}</Popover.Dropdown>
    </Popover>
  );
}
