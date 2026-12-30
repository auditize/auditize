import {
  ActionIcon,
  Anchor,
  Box,
  Button,
  Checkbox,
  Group,
  Loader,
  RenderTreeNodePayload,
  ScrollArea,
  Space,
  Stack,
  Text,
  Tree,
  TreeNodeData,
  useTree,
  UseTreeReturnType,
} from "@mantine/core";
import { IconChevronDown, IconChevronRight } from "@tabler/icons-react";
import { QueryClient, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";

import { iconSize } from "@/utils/ui";

import {
  getAllAssignableLogEntities,
  getAllReadableLogEntities,
  getAssignableLogEntity,
  getReadableLogEntity,
  LogEntity,
} from "../api";

// Where the entities are loaded from (and the react-query keys they are
// cached under)
interface EntitySource {
  entitiesQueryKey: string;
  entityQueryKey: string;
  getEntities: (
    repoId: string,
    parentEntityRef?: string | null,
  ) => Promise<LogEntity[]>;
  getEntity: (repoId: string, entityRef: string) => Promise<LogEntity>;
}

// The entities readable by the user (log browsing)
const READABLE_LOG_ENTITY_SOURCE: EntitySource = {
  entitiesQueryKey: "logEntities",
  entityQueryKey: "logEntity",
  getEntities: getAllReadableLogEntities,
  getEntity: getReadableLogEntity,
};

// All the entities of the repository (role management)
const ASSIGNABLE_LOG_ENTITY_SOURCE: EntitySource = {
  entitiesQueryKey: "assignableLogEntities",
  entityQueryKey: "assignableLogEntity",
  getEntities: getAllAssignableLogEntities,
  getEntity: getAssignableLogEntity,
};

function findNode(
  nodes: TreeNodeData[],
  nodeValue: string,
): TreeNodeData | null {
  for (const node of nodes) {
    if (node.value === nodeValue) {
      return node;
    }
    if (node.children) {
      const found = findNode(node.children, nodeValue);
      if (found) {
        return found;
      }
    }
  }
  return null;
}

function hasAnyChildNodeChecked(node: TreeNodeData, checkNodeValues: string[]) {
  if (checkNodeValues.includes(node.value)) {
    return true;
  }
  if (node.children) {
    for (const child of node.children) {
      if (hasAnyChildNodeChecked(child, checkNodeValues)) {
        return true;
      }
    }
  }
  return false;
}

// Query key of the entities whose parent is parentEntityRef (or of the top
// entities if parentEntityRef is not set)
function entitiesQueryKey(
  source: EntitySource,
  repoId: string,
  parentEntityRef?: string | null,
) {
  return parentEntityRef
    ? [source.entitiesQueryKey, repoId, parentEntityRef]
    : [source.entitiesQueryKey, repoId];
}

async function fetchLogEntitySiblings(
  queryClient: QueryClient,
  source: EntitySource,
  repoId: string,
  entityRef: string,
  staleTime = Infinity,
): Promise<LogEntity[]> {
  const entity = await queryClient.fetchQuery({
    queryKey: [source.entityQueryKey, repoId, entityRef],
    queryFn: () => source.getEntity(repoId, entityRef),
    staleTime,
  });
  return queryClient.fetchQuery({
    queryKey: entitiesQueryKey(source, repoId, entity.parentEntityRef),
    queryFn: () => source.getEntities(repoId, entity.parentEntityRef),
    staleTime,
  });
}

// Return the entity and its siblings, the entity is guaranteed to be part of
// the result.
// NB: the requests go through the query cache, so that the selected entities
// are displayed without delay once they have been loaded
async function getLogEntitySiblings(
  queryClient: QueryClient,
  source: EntitySource,
  repoId: string,
  entityRef: string,
): Promise<LogEntity[]> {
  const includesEntity = (entities: LogEntity[]) =>
    entities.some((entity) => entity.ref === entityRef);

  let siblings = await fetchLogEntitySiblings(
    queryClient,
    source,
    repoId,
    entityRef,
  );
  if (!includesEntity(siblings)) {
    // The entity may be more recent than the cached siblings: bypass the cache
    siblings = await fetchLogEntitySiblings(
      queryClient,
      source,
      repoId,
      entityRef,
      0,
    );
  }
  if (!includesEntity(siblings)) {
    throw new Error(`Entity ${entityRef} not found among its siblings`);
  }
  return siblings;
}

function logEntityToTreeNodeData(entity: LogEntity): TreeNodeData {
  return {
    value: entity.ref,
    label: entity.name,
    // An empty array means that the node has children, but they have not been loaded yet
    children: entity.hasChildren ? [] : undefined,
  };
}

// Load the ancestors of an entity (and their siblings) and attach them to the
// tree data (in place)
async function completeTreeDataWithEntity(
  queryClient: QueryClient,
  source: EntitySource,
  repoId: string,
  data: TreeNodeData[],
  entityRef: string,
): Promise<void> {
  let lookedUpEntityRef = entityRef;
  let lookedUpEntitySiblingNodes: TreeNodeData[] = [];
  while (true) {
    const entitySiblings = await getLogEntitySiblings(
      queryClient,
      source,
      repoId,
      lookedUpEntityRef,
    );
    const { parentEntityRef } = entitySiblings[0];
    if (!parentEntityRef) {
      // The top entity is missing from the tree data, which means that it was
      // missing from the cached top entities. They have just been refreshed:
      // the tree data is about to be rebuilt from them, and then completed.
      return;
    }
    const entitySiblingNodes = entitySiblings.map(logEntityToTreeNodeData);
    const entityNode = findNode(entitySiblingNodes, lookedUpEntityRef)!;
    if (lookedUpEntitySiblingNodes.length > 0) {
      entityNode.children = lookedUpEntitySiblingNodes;
    }
    lookedUpEntitySiblingNodes = entitySiblingNodes;
    const parentNode = findNode(data, parentEntityRef);
    if (parentNode) {
      parentNode.children = lookedUpEntitySiblingNodes;
      break;
    } else {
      lookedUpEntityRef = parentEntityRef;
    }
  }
}

// Load the missing entities into the tree data (in place) and return the refs
// of the entities that could not be loaded (e.g. entity removed by log
// expiration), without letting them prevent the other entities from loading
async function completeTreeData(
  queryClient: QueryClient,
  source: EntitySource,
  repoId: string,
  data: TreeNodeData[],
  entityRefs: string[],
): Promise<string[]> {
  const unresolvedEntityRefs: string[] = [];
  for (const entityRef of entityRefs) {
    if (findNode(data, entityRef)) {
      continue;
    }
    try {
      await completeTreeDataWithEntity(
        queryClient,
        source,
        repoId,
        data,
        entityRef,
      );
    } catch {
      unresolvedEntityRefs.push(entityRef);
    }
  }
  return unresolvedEntityRefs;
}

function useLogEntityChildrenFetcher({
  source,
  repoId,
  tree,
  node,
  expanded,
}: {
  source: EntitySource;
  repoId: string;
  tree: UseTreeReturnType;
  node: TreeNodeData;
  expanded: boolean;
}): boolean {
  const query = useQuery({
    queryKey: entitiesQueryKey(source, repoId, node.value),
    queryFn: () => source.getEntities(repoId!, node.value),
    enabled: expanded && node.children?.length === 0,
  });

  useEffect(() => {
    // NB: query.data may come from the cache while the children have already
    // been loaded (e.g. by completeTreeData): don't replace them, as it would
    // drop the descendants already attached to them
    if (query.data && node.children?.length === 0) {
      node.children = query.data.map(logEntityToTreeNodeData);
      // force tree to re-render
      if (expanded) {
        tree.expand(node.value);
      }
    }
  }, [query.data]);

  return query.isLoading;
}

function useLogEntitiesTreeData(
  source: EntitySource,
  repoId: string,
  entityRefs: string[],
) {
  const queryClient = useQueryClient();
  const query = useQuery({
    queryKey: entitiesQueryKey(source, repoId),
    queryFn: () => source.getEntities(repoId),
    enabled: !!repoId,
  });
  const [data, setData] = useState<TreeNodeData[]>([]);
  const [dataRepoId, setDataRepoId] = useState<string | null>(null);
  // Selected entities that could not be loaded: they are not looked up again,
  // so that the tree is displayed anyway instead of loading forever
  const [unresolvedEntityRefs, setUnresolvedEntityRefs] = useState<string[]>(
    [],
  );

  useEffect(() => {
    if (query.data) {
      setData(() => query.data.map(logEntityToTreeNodeData));
      setDataRepoId(repoId);
      setUnresolvedEntityRefs([]);
    }
  }, [query.data]);

  // Make sure the data we are working on is for the current repo
  const dataReady = dataRepoId === repoId;
  const needsCompletion =
    dataReady &&
    data.length > 0 &&
    entityRefs.some(
      (entityRef) =>
        !unresolvedEntityRefs.includes(entityRef) && !findNode(data, entityRef),
    );

  useEffect(() => {
    if (needsCompletion) {
      completeTreeData(
        queryClient,
        source,
        repoId!,
        data,
        entityRefs.filter((ref) => !unresolvedEntityRefs.includes(ref)),
      ).then((unresolved) => {
        // completeTreeData mutates data in place: return a new array
        // reference so that React re-renders the tree with the completed nodes
        setData((data) => [...data]);
        if (unresolved.length > 0) {
          setUnresolvedEntityRefs((refs) => [...refs, ...unresolved]);
        }
      });
    }
  }, [data, entityRefs]);

  // NB: if the root entities cannot be loaded, stop loading and let the tree
  // display its empty state
  const loading = !!repoId && !query.isError && (!dataReady || needsCompletion);

  return { data, loading };
}

function TreeNodeExpander({
  tree,
  node,
  expanded,
  loading,
}: {
  tree: UseTreeReturnType;
  node: TreeNodeData;
  expanded: boolean;
  loading: boolean;
}) {
  return node.children ? (
    <ActionIcon
      onClick={() =>
        expanded ? tree.collapse(node.value) : tree.expand(node.value)
      }
      variant="transparent"
      p="0"
      size="20px"
    >
      {expanded ? (
        loading ? (
          <Loader size={16} />
        ) : (
          <IconChevronDown style={iconSize(20)} />
        )
      ) : (
        <IconChevronRight style={iconSize(20)} />
      )}
    </ActionIcon>
  ) : (
    <Space w="20px" />
  );
}

function ScrollableTree({
  data,
  loading,
  tree,
  renderNode,
  onClear,
  width = "250px",
  maxHeight = 200,
  selectedCount,
  readOnly = false,
}: {
  data: TreeNodeData[];
  loading: boolean;
  tree: UseTreeReturnType;
  renderNode: (payload: RenderTreeNodePayload) => React.ReactNode;
  onClear: () => void;
  width?: string;
  maxHeight?: number;
  // Number of selected nodes, displayed in the footer when provided
  selectedCount?: number;
  readOnly?: boolean;
}) {
  const { t } = useTranslation();
  if (loading) {
    return (
      <Group justify="center" w={width} p="md">
        <Loader size="sm" />
      </Group>
    );
  }
  return data.length > 0 ? (
    <Stack gap="0" p="0">
      <ScrollArea.Autosize type="hover" mah={maxHeight} p="8px" pr="0">
        <Box w={width}>
          <Tree
            data={data}
            tree={tree}
            levelOffset={18}
            expandOnClick={false}
            renderNode={renderNode}
          />
        </Box>
      </ScrollArea.Autosize>
      {(selectedCount !== undefined || !readOnly) && (
        <Group
          justify="space-between"
          px="sm"
          py="6px"
          style={{
            borderTopStyle: "solid",
            borderTopWidth: "1px",
            borderColor: "var(--mantine-color-gray-2)",
          }}
        >
          {selectedCount !== undefined && (
            <Text size="xs" c="dimmed">
              {t("log.entitySelector.selectedCount", { count: selectedCount })}
            </Text>
          )}
          {!readOnly && (
            <Anchor onClick={onClear}>
              <Text size="xs">{t("common.clear")}</Text>
            </Anchor>
          )}
        </Group>
      )}
    </Stack>
  ) : (
    <Text c="var(--mantine-color-gray-6)" p="sm" size="sm">
      {t("common.noData")}
    </Text>
  );
}

function TreeNode({
  source,
  repoId,
  selectedNodeValue,
  onChange,
  node,
  expanded,
  elementProps,
  tree,
}: {
  source: EntitySource;
  repoId: string;
  selectedNodeValue: string | null;
  onChange: (value: string) => void;
  node: TreeNodeData;
  expanded: boolean;
  elementProps: any;
  tree: UseTreeReturnType;
}) {
  const loading = useLogEntityChildrenFetcher({
    source,
    repoId,
    tree,
    node,
    expanded,
  });
  const checked = node.value === selectedNodeValue;
  const indeterminate =
    !checked &&
    selectedNodeValue &&
    hasAnyChildNodeChecked(node, [selectedNodeValue]);

  return (
    <Group {...elementProps}>
      <Group gap={0}>
        <TreeNodeExpander
          tree={tree}
          node={node}
          expanded={expanded}
          loading={loading}
        />
        <Button
          onClick={() => (!checked ? onChange(node.value) : onChange(""))}
          variant={checked ? "light" : "transparent"}
          size="sm"
          h="1.75rem"
          color={
            checked || indeterminate
              ? "var(--mantine-color-blue214-6)"
              : "black"
          }
          p="0.30rem"
          style={
            !checked && !indeterminate ? { fontWeight: "normal" } : undefined
          }
        >
          {node.label}
        </Button>
      </Group>
    </Group>
  );
}

function CheckTreeNode({
  source,
  repoId,
  entityRefs,
  onChange,
  node,
  expanded,
  elementProps,
  tree,
  readOnly = false,
}: {
  source: EntitySource;
  repoId: string;
  entityRefs: string[];
  onChange: (value: string[]) => void;
  node: TreeNodeData;
  expanded: boolean;
  elementProps: any;
  tree: UseTreeReturnType;
  readOnly?: boolean;
}) {
  const loading = useLogEntityChildrenFetcher({
    source,
    repoId,
    tree,
    node,
    expanded,
  });
  const checked = entityRefs.includes(node.value);
  const indeterminate = !checked && hasAnyChildNodeChecked(node, entityRefs);

  const handleCheck = () => {
    if (readOnly) {
      return;
    }
    if (!checked) {
      onChange([...entityRefs, node.value]);
    } else {
      onChange(entityRefs.filter((ref) => ref !== node.value));
    }
  };

  return (
    <Group {...elementProps} style={{ cursor: "default" }}>
      <Group gap="0px" p="4px">
        <TreeNodeExpander
          tree={tree}
          node={node}
          expanded={expanded}
          loading={loading}
        />
        <Space w="8px" />
        <Checkbox.Indicator
          checked={checked}
          indeterminate={indeterminate}
          onClick={handleCheck}
          disabled={readOnly}
          size="xs"
        />
        <Space w="6px" />
        <Text onClick={handleCheck} size="sm" style={{ cursor: "default" }}>
          {node.label}
        </Text>
      </Group>
    </Group>
  );
}

export function EntitySelector({
  repoId,
  entityRef,
  onChange,
}: {
  repoId: string | null;
  entityRef: string;
  onChange: (value: string) => void;
}) {
  const entityRefs = useMemo(() => (entityRef ? [entityRef] : []), [entityRef]);
  const { data, loading } = useLogEntitiesTreeData(
    READABLE_LOG_ENTITY_SOURCE,
    repoId!,
    entityRefs,
  );
  const tree = useTree({});

  return (
    <ScrollableTree
      data={data}
      loading={loading}
      tree={tree}
      renderNode={({ node, expanded, elementProps, tree }) => (
        <TreeNode
          source={READABLE_LOG_ENTITY_SOURCE}
          repoId={repoId!}
          selectedNodeValue={entityRef}
          onChange={onChange}
          node={node}
          expanded={expanded}
          elementProps={elementProps}
          tree={tree}
        />
      )}
      onClear={() => entityRef !== "" && onChange("")}
    />
  );
}

interface MultiEntitySelectorProps {
  repoId: string;
  entityRefs: string[];
  onChange: (entityRefs: string[]) => void;
}

// NB: only used for role management, hence all the entities of the
// repository are proposed
export function MultiEntitySelector({
  repoId,
  entityRefs,
  onChange,
  width,
  maxHeight,
  withSelectedCount = false,
  readOnly = false,
}: MultiEntitySelectorProps & {
  width?: string;
  maxHeight?: number;
  withSelectedCount?: boolean;
  readOnly?: boolean;
}) {
  const { data, loading } = useLogEntitiesTreeData(
    ASSIGNABLE_LOG_ENTITY_SOURCE,
    repoId,
    entityRefs,
  );
  const tree = useTree({});

  return (
    <ScrollableTree
      data={data}
      loading={loading}
      tree={tree}
      renderNode={({ node, expanded, elementProps, tree }) => (
        <CheckTreeNode
          source={ASSIGNABLE_LOG_ENTITY_SOURCE}
          repoId={repoId}
          entityRefs={entityRefs}
          onChange={onChange}
          node={node}
          expanded={expanded}
          elementProps={elementProps}
          tree={tree}
          readOnly={readOnly}
        />
      )}
      onClear={() => onChange([])}
      width={width}
      maxHeight={maxHeight}
      selectedCount={withSelectedCount ? entityRefs.length : undefined}
      readOnly={readOnly}
    />
  );
}
