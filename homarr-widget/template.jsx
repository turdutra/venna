<Stack gap="xs" p="xs" h="100%">
  <SubFetch requestId="feed" params={{}} refreshInterval={60000} errorMessage="Venna is unreachable">
    {(r) => (
      <Stack gap="xs" h="100%">
        <Group justify="space-between" wrap="nowrap">
          <Group gap={6} wrap="nowrap">
            <Text fw={700} size="sm">News</Text>
            {r.total_unread > 0 ? <Badge size="sm" variant="light">{r.total_unread} unread</Badge> : <Badge size="sm" color="green" variant="light">All read</Badge>}
          </Group>
          <RefreshButton requestId="feed" />
        </Group>
        <Tabs defaultValue="all" variant="pills" radius="sm">
          <ScrollArea type="never">
            <Tabs.List style={{ flexWrap: "nowrap" }}>
              {(r.tabs ?? []).map((t) => (
                <Tabs.Tab key={t.key} value={t.key} size="xs" rightSection={t.unread > 0 ? <Badge size="xs" variant="light" circle={t.unread < 10}>{t.unread}</Badge> : null}>
                  {t.name}
                </Tabs.Tab>
              ))}
            </Tabs.List>
          </ScrollArea>
          {(r.tabs ?? []).map((t) => (
            <Tabs.Panel key={t.key} value={t.key} pt="xs">
              <ScrollArea.Autosize mah={420} type="auto">
                <Stack gap={4}>
                  {(t.items ?? []).length === 0 ? <Text size="xs" c="dimmed">Nothing new here.</Text> : null}
                  {(t.items ?? []).map((it) => (
                    <Group key={t.key + "-" + it.id} justify="space-between" wrap="nowrap" gap={6}>
                      {options.images !== "hide" && it.image ? (
                        <Image src={it.image} w={56} h={40} radius="sm" fit="cover" style={{ flex: "none", opacity: it.read ? 0.6 : 1 }} />
                      ) : null}
                      <Stack gap={0} miw={0} style={{ flex: 1 }}>
                        <Anchor href={it.open_url} target="_blank" size="sm" lineClamp={2} c={it.read ? "dimmed" : undefined} fw={it.read ? 400 : 600}>
                          {it.title}
                        </Anchor>
                        <Group gap={6} wrap="nowrap">
                          <Text size="xs" c="dimmed" lineClamp={1}>{it.feed + " · " + it.age + (it.score >= 0 ? " · " + it.score + "% match" : "")}</Text>
                          {it.comments_url ? <Anchor href={it.comments_url} target="_blank" size="xs" c="dimmed" style={{ whiteSpace: "nowrap" }}>{it.comments_label}</Anchor> : null}
                        </Group>
                      </Stack>
                      <Group gap={2} wrap="nowrap">
                        <ActionButton requestId="vote" size="compact-xs" variant={it.vote === 1 ? "filled" : "subtle"} color="green" params={{ id: it.id, value: it.vote === 1 ? 0 : 1 }} aria-label="Thumbs up">
                          <Icon name="thumb-up" size={14} />
                        </ActionButton>
                        <ActionButton requestId="vote" size="compact-xs" variant={it.vote === -1 ? "filled" : "subtle"} color="red" params={{ id: it.id, value: it.vote === -1 ? 0 : -1 }} aria-label="Thumbs down">
                          <Icon name="thumb-down" size={14} />
                        </ActionButton>
                        {it.read ? null : (
                          <ActionButton requestId="read" size="compact-xs" variant="subtle" color="gray" params={{ id: it.id }} aria-label="Mark read">
                            <Icon name="check" size={14} />
                          </ActionButton>
                        )}
                      </Group>
                    </Group>
                  ))}
                </Stack>
              </ScrollArea.Autosize>
            </Tabs.Panel>
          ))}
        </Tabs>
      </Stack>
    )}
  </SubFetch>
</Stack>
