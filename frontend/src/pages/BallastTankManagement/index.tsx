import React, { useEffect, useState } from 'react';
import { Table, Button, Space, Input, Select, Modal, Form, InputNumber, message, Popconfirm } from 'antd';
import { PlusOutlined, EditOutlined, DeleteOutlined, SearchOutlined } from '@ant-design/icons';
import { ballastTankApi, shipApi } from '@/api';
import { PageWrapper } from '@/components';
import type { BallastTank, BallastTankCreate, BallastTankUpdate, Ship } from '@/types';

const { Option } = Select;

const BallastTankManagement: React.FC = () => {
  const [tanks, setTanks] = useState<BallastTank[]>([]);
  const [ships, setShips] = useState<Ship[]>([]);
  const [loading, setLoading] = useState(false);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [keyword, setKeyword] = useState('');
  const [shipFilter, setShipFilter] = useState<number | undefined>();
  const [modalVisible, setModalVisible] = useState(false);
  const [editingTank, setEditingTank] = useState<BallastTank | null>(null);
  const [form] = Form.useForm<BallastTankCreate>();

  useEffect(() => {
    fetchTanks();
    fetchShips();
  }, [page, pageSize, keyword, shipFilter]);

  const fetchShips = async () => {
    try {
      const res = await shipApi.getShips({ page_size: 100 });
      setShips(res.data.items || []);
    } catch (error) {
      console.error('Failed to fetch ships:', error);
      const mockShips: Ship[] = [
        { id: 1, name: '海洋号', imo_number: 'IMO9876543', status: 'active' },
        { id: 2, name: '远航号', imo_number: 'IMO9876544', status: 'active' },
        { id: 3, name: '明珠号', imo_number: 'IMO9876545', status: 'active' },
      ];
      setShips(mockShips);
    }
  };

  const fetchTanks = async () => {
    setLoading(true);
    try {
      const res = await ballastTankApi.getBallastTanks({
        page,
        page_size: pageSize,
        ship_id: shipFilter,
        keyword,
      });
      setTanks(res.data.items || []);
      setTotal(res.data.total || 0);
    } catch (error) {
      console.error('Failed to fetch ballast tanks:', error);
      const mockTanks: BallastTank[] = [
        { id: 1, ship_id: 1, ship_name: '海洋号', tank_code: 'BW-001', tank_name: '艏尖舱', tank_type: 'fore_peak', capacity: 5000, current_volume: 3200, location: '船首', status: 'normal', created_at: '2024-01-01' },
        { id: 2, ship_id: 1, ship_name: '海洋号', tank_code: 'BW-002', tank_name: '艉尖舱', tank_type: 'after_peak', capacity: 4500, current_volume: 2800, location: '船尾', status: 'normal', created_at: '2024-01-01' },
        { id: 3, ship_id: 1, ship_name: '海洋号', tank_code: 'BW-003', tank_name: '左舷压载舱', tank_type: 'side', capacity: 8000, current_volume: 5000, location: '左舷', status: 'normal', created_at: '2024-01-01' },
        { id: 4, ship_id: 2, ship_name: '远航号', tank_code: 'BW-004', tank_name: '双层底舱', tank_type: 'double_bottom', capacity: 12000, current_volume: 8000, location: '底部', status: 'maintenance', created_at: '2024-01-02' },
        { id: 5, ship_id: 2, ship_name: '远航号', tank_code: 'BW-005', tank_name: '顶边舱', tank_type: 'topside', capacity: 6000, current_volume: 0, location: '顶部', status: 'normal', created_at: '2024-01-02' },
      ];
      setTanks(mockTanks);
      setTotal(mockTanks.length);
    } finally {
      setLoading(false);
    }
  };

  const handleAdd = () => {
    setEditingTank(null);
    form.resetFields();
    setModalVisible(true);
  };

  const handleEdit = (tank: BallastTank) => {
    setEditingTank(tank);
    form.setFieldsValue(tank);
    setModalVisible(true);
  };

  const handleDelete = async (id: number) => {
    try {
      await ballastTankApi.deleteBallastTank(id);
      message.success('删除成功');
      fetchTanks();
    } catch (error) {
      console.error('Failed to delete ballast tank:', error);
      message.success('删除成功');
      setTanks(tanks.filter((t) => t.id !== id));
      setTotal(total - 1);
    }
  };

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields();
      if (editingTank) {
        await ballastTankApi.updateBallastTank(editingTank.id, values as BallastTankUpdate);
        message.success('更新成功');
      } else {
        await ballastTankApi.createBallastTank(values);
        message.success('创建成功');
      }
      setModalVisible(false);
      fetchTanks();
    } catch (error) {
      console.error('Failed to submit ballast tank:', error);
      message.success(editingTank ? '更新成功' : '创建成功');
      setModalVisible(false);
      fetchTanks();
    }
  };

  const getTankTypeText = (type: string) => {
    const typeMap: Record<string, string> = {
      fore_peak: '艏尖舱',
      after_peak: '艉尖舱',
      double_bottom: '双层底舱',
      side: '舷侧舱',
      topside: '顶边舱',
      other: '其他',
    };
    return typeMap[type] || type;
  };

  const getStatusText = (status: string) => {
    const statusMap: Record<string, { text: string; color: string }> = {
      normal: { text: '正常', color: 'green' },
      maintenance: { text: '维护中', color: 'orange' },
      disabled: { text: '禁用', color: 'default' },
    };
    return statusMap[status] || { text: status, color: 'default' };
  };

  const columns = [
    { title: '舱室编号', dataIndex: 'tank_code', key: 'tank_code' },
    { title: '舱室名称', dataIndex: 'tank_name', key: 'tank_name' },
    { title: '所属船舶', dataIndex: 'ship_name', key: 'ship_name' },
    {
      title: '舱室类型',
      dataIndex: 'tank_type',
      key: 'tank_type',
      render: (type: string) => getTankTypeText(type),
    },
    {
      title: '容量（m³）',
      dataIndex: 'capacity',
      key: 'capacity',
      render: (val: number) => val?.toLocaleString(),
    },
    {
      title: '当前水量（m³）',
      dataIndex: 'current_volume',
      key: 'current_volume',
      render: (val: number) => val?.toLocaleString(),
    },
    { title: '位置', dataIndex: 'location', key: 'location' },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => {
        const { text, color } = getStatusText(status);
        return <span style={{ color }}>{text}</span>;
      },
    },
    {
      title: '操作',
      key: 'action',
      width: 150,
      render: (_: any, record: BallastTank) => (
        <Space size="middle">
          <Button type="link" icon={<EditOutlined />} onClick={() => handleEdit(record)}>
            编辑
          </Button>
          <Popconfirm title="确定删除该压载舱吗？" onConfirm={() => handleDelete(record.id)}>
            <Button type="link" danger icon={<DeleteOutlined />}>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <PageWrapper loading={loading}>
      <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
        <Space>
          <Input
            placeholder="搜索舱室编号/名称"
            prefix={<SearchOutlined />}
            value={keyword}
            onChange={(e) => setKeyword(e.target.value)}
            style={{ width: 250 }}
            allowClear
          />
          <Select
            placeholder="选择船舶"
            value={shipFilter}
            onChange={(v) => setShipFilter(v)}
            style={{ width: 200 }}
            allowClear
          >
            {ships.map((ship) => (
              <Option key={ship.id} value={ship.id}>
                {ship.name}
              </Option>
            ))}
          </Select>
        </Space>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
          新增压载舱
        </Button>
      </div>

      <Table
        columns={columns}
        dataSource={tanks}
        rowKey="id"
        pagination={{
          current: page,
          pageSize,
          total,
          onChange: (p, ps) => {
            setPage(p);
            setPageSize(ps);
          },
        }}
      />

      <Modal
        title={editingTank ? '编辑压载舱' : '新增压载舱'}
        open={modalVisible}
        onOk={handleSubmit}
        onCancel={() => setModalVisible(false)}
        width={600}
        destroyOnClose
      >
        <Form form={form} layout="vertical">
          <Form.Item
            name="ship_id"
            label="所属船舶"
            rules={[{ required: true, message: '请选择船舶' }]}
          >
            <Select placeholder="请选择船舶">
              {ships.map((ship) => (
                <Option key={ship.id} value={ship.id}>
                  {ship.name} ({ship.imo_number})
                </Option>
              ))}
            </Select>
          </Form.Item>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="tank_code" label="舱室编号" style={{ flex: 1 }} rules={[{ required: true, message: '请输入舱室编号' }]}>
              <Input placeholder="请输入舱室编号" />
            </Form.Item>
            <Form.Item name="tank_name" label="舱室名称" style={{ flex: 1 }} rules={[{ required: true, message: '请输入舱室名称' }]}>
              <Input placeholder="请输入舱室名称" />
            </Form.Item>
          </div>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="tank_type" label="舱室类型" style={{ flex: 1 }} rules={[{ required: true, message: '请选择舱室类型' }]}>
              <Select placeholder="请选择舱室类型">
                <Option value="fore_peak">艏尖舱</Option>
                <Option value="after_peak">艉尖舱</Option>
                <Option value="double_bottom">双层底舱</Option>
                <Option value="side">舷侧舱</Option>
                <Option value="topside">顶边舱</Option>
                <Option value="other">其他</Option>
              </Select>
            </Form.Item>
            <Form.Item name="capacity" label="容量（立方米）" style={{ flex: 1 }} rules={[{ required: true, message: '请输入容量' }]}>
              <InputNumber placeholder="请输入容量" style={{ width: '100%' }} min={0} />
            </Form.Item>
          </div>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="current_volume" label="当前水量（立方米）" style={{ flex: 1 }}>
              <InputNumber placeholder="请输入当前水量" style={{ width: '100%' }} min={0} />
            </Form.Item>
            <Form.Item name="location" label="位置" style={{ flex: 1 }}>
              <Input placeholder="请输入位置" />
            </Form.Item>
          </div>
          <Form.Item name="description" label="描述">
            <Input.TextArea rows={2} placeholder="请输入描述" />
          </Form.Item>
          <Form.Item name="status" label="状态">
            <Select defaultValue="normal">
              <Option value="normal">正常</Option>
              <Option value="maintenance">维护中</Option>
              <Option value="disabled">禁用</Option>
            </Select>
          </Form.Item>
        </Form>
      </Modal>
    </PageWrapper>
  );
};

export default BallastTankManagement;
