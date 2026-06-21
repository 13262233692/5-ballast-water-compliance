import { lazy } from 'react';
import {
  DashboardOutlined,
  RocketOutlined,
  SwapOutlined,
  DatabaseOutlined,
  ExperimentOutlined,
  PictureOutlined,
  FileTextOutlined,
  SettingOutlined,
} from '@ant-design/icons';

const Dashboard = lazy(() => import('@/pages/Dashboard'));
const ShipManagement = lazy(() => import('@/pages/ShipManagement'));
const VoyageManagement = lazy(() => import('@/pages/VoyageManagement'));
const BallastTankManagement = lazy(() => import('@/pages/BallastTankManagement'));
const SampleManagement = lazy(() => import('@/pages/SampleManagement'));
const InspectionManagement = lazy(() => import('@/pages/InspectionManagement'));
const DischargeDeclaration = lazy(() => import('@/pages/DischargeDeclaration'));
const ConfigManagement = lazy(() => import('@/pages/ConfigManagement'));

export interface RouteConfig {
  path: string;
  element: React.LazyExoticComponent<React.ComponentType<any>>;
  label: string;
  icon?: React.ReactNode;
  children?: RouteConfig[];
}

export const routes: RouteConfig[] = [
  {
    path: '/',
    element: Dashboard,
    label: '首页',
    icon: <DashboardOutlined />,
  },
  {
    path: '/ships',
    element: ShipManagement,
    label: '船舶管理',
    icon: <RocketOutlined />,
  },
  {
    path: '/voyages',
    element: VoyageManagement,
    label: '航次管理',
    icon: <SwapOutlined />,
  },
  {
    path: '/ballast-tanks',
    element: BallastTankManagement,
    label: '压载舱管理',
    icon: <DatabaseOutlined />,
  },
  {
    path: '/samples',
    element: SampleManagement,
    label: '采样管理',
    icon: <ExperimentOutlined />,
  },
  {
    path: '/inspection',
    element: InspectionManagement,
    label: '检测管理',
    icon: <PictureOutlined />,
  },
  {
    path: '/discharge',
    element: DischargeDeclaration,
    label: '排放申报',
    icon: <FileTextOutlined />,
  },
  {
    path: '/config',
    element: ConfigManagement,
    label: '配置管理',
    icon: <SettingOutlined />,
  },
];

export default routes;
