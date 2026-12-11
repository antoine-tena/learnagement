import { memo, type MouseEvent } from "react";
import { Handle, Position } from "@xyflow/react";
import { useInfosModuleStore } from "@/app/store/useInfosModuleStore";
import type { CourseData, ModuleSequenceNodeData } from "@/app/modules/maquetteModule/types";

function CustomNode({data, setDisplayCardCourse}: { data: ModuleSequenceNodeData, setDisplayCardCourse: (course: CourseData) => void}){
  const { module } = useInfosModuleStore();

  const handleClick = (e: MouseEvent) => {
    e.stopPropagation();

    const info = data.sequenceInfo;
    if (!info) {
      return;
    }

    setDisplayCardCourse({
      label: data.label,
      moduleCode: info.code_module ?? module.code_module,
      session: data.session,
      duration: info.duree_h,
      color: data.color,
      typeCourse: info.type,
      currentNumber: info.numero_ordre,
      totalNumber: info.nombre,
    });
  };

  return (
    <div
      className={`px-10 py-2.5 shadow-md rounded-md border-2 border-stone-400 ${data.color}`}
      onClick={handleClick}
    >
      <div className={"text-lg font-bold"}>{data.label}</div>

      <Handle type="target" position={Position.Left} className={"opacity-0"} />
      <Handle type="source" position={Position.Right} className={"opacity-0"} />
    </div>
  );
}

export default memo(CustomNode);
