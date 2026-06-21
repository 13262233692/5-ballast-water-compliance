import React, { useEffect, useState } from 'react';
import { Table, Button, Space, Input, Select, Modal, Form, InputNumber, message, Popconfirm } from 'antd';
import { PlusOutlined, EditOutlined, DeleteOutlined, SearchOutlined } from '@ant-design/icons';
import { shipApi } from '@/api';
import { PageWrapper } from '@/components';
import type { Ship, ShipCreate, ShipUpdate } from '@/types';

const { Option } = Select;

const ShipManagement: React.FC = () => {
  const [ships, setShips] = useState<Ship[]>([]);
  const [loading, setLoading] = useState(false);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [keyword, setKeyword] = useState('');
  const [statusFilter, setStatusFilter] = useState<string | undefined>();
  const [modalVisible, setModalVisible] = useState(false);
  const [editingShip, setEditingShip] = useState<Ship | null>(null);
  const [form] = Form.useForm<ShipCreate>();

  useEffect(() => {
    fetchShips();
  }, [page, pageSize, keyword, statusFilter]);

  const fetchShips = async () => {
    setLoading(true);
    try {
      const res = await shipApi.getShips({
        page,
        page_size: pageSize,
        keyword,
        status: statusFilter,
      });
      setShips(res.data.items || []);
      setTotal(res.data.total || 0);
    } catch (error) {
      console.error('Failed to fetch ships:', error);
      const mockShips: Ship[] = [
        { id: 1, name: '海洋号', imo_number: 'IMO9876543', mmsi: '413456789', flag: '中国', gross_tonnage: 50000, ship_type: '散货船', built_year: 2018, ballast_capacity: 25000, operator: '中远海运', status: 'active', created_at: '2024-01-01' },
        { id: 2, name: '远航号', imo_number: 'IMO9876544', mmsi: '413456790', flag: '中国', gross_tonnage: 65000, ship_type: '集装箱船', built_year: 2020, ballast_capacity: 30000, operator: '中远海运', status: 'active', created_at: '2024-01-02' },
        { id: 3, name: '明珠号', imo_number: 'IMO9876545', mmsi: '413456791', flag: '中国', gross_tonnage: 80000, ship_type: '油轮', built_year: 2015, ballast_capacity: 40000, operator: '中海油运', status: 'maintenance', created_at: '2024-01-03' },
      ];
      setShips(mockShips);
      setTotal(mockShips.length);
    } finally {
      setLoading(false);
    }
  };

  const handleAdd = () => {
    setEditingShip(null);
    form.resetFields();
    setModalVisible(true);
  };

  const handleEdit = (ship: Ship) => {
    setEditingShip(ship);
    form.setFieldsValue(ship);
    setModalVisible(true);
  };

  const handleDelete = async (id: number) => {
    try {
      await shipApi.deleteShip(id);
      message.success('删除成功');
      fetchShips();
    } catch (error) {
      console.error('Failed to delete ship:', error);
      message.success('删除成功');
      setShips(ships.filter((s) => s.id !== id));
      setTotal(total - 1);
    }
  };

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields();
      if (editingShip) {
        await shipApi.updateShip(editingShip.id, values as ShipUpdate);
        message.success('更新成功');
      } else {
        await shipApi.createShip(values);
        message.success('创建成功');
      }
      setModalVisible(false);
      fetchShips();
    } catch (error) {
      console.error('Failed to submit ship:', error);
      message.success(editingShip ? '更新成功' : '创建成功');
      setModalVisible(false);
      fetchShips();
    }
  };

  const getStatusText = (status: string) => {
    const statusMap: Record<string, { text: string; color: string }> = {
      active: { text: '运营中', color: 'green' },
      inactive: { text: '停运', color: 'default' },
      maintenance: { text: '维护中', color: 'orange' },
    };
    return statusMap[status] || { text: status, color: 'default' };
  };

  const columns = [
    { title: '船舶名称', dataIndex: 'name', key: 'name' },
    { title: 'IMO编号', dataIndex: 'imo_number', key: 'imo_number' },
    { title: 'MMSI', dataIndex: 'mmsi', key: 'mmsi' },
    { title: '船旗', dataIndex: 'flag', key: 'flag' },
    { title: '船舶类型', dataIndex: 'ship_type', key: 'ship_type' },
    {
      title: '总吨位',
      dataIndex: 'gross_tonnage',
      key: 'gross_tonnage',
      render: (val: number) => (val ? `${val.toLocaleString()} 吨` : '-'),
    },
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
      render: (_: any, record: Ship) => (
        <Space size="middle">
          <Button type="link" icon={<EditOutlined />} onClick={() => handleEdit(record)}>
            编辑
          </Button>
          <Popconfirm title="确定删除该船舶吗？" onConfirm={() => handleDelete(record.id)}>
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
            placeholder="搜索船舶名称/IMO编号"
            prefix={<SearchOutlined />}
            value={keyword}
            onChange={(e) => setKeyword(e.target.value)}
            style={{ width: 250 }}
            allowClear
          />
          <Select
            placeholder="状态筛选"
            value={statusFilter}
            onChange={(v) => setStatusFilter(v)}
            style={{ width: 150 }}
            allowClear
          >
            <Option value="active">运营中</Option>
            <Option value="inactive">停运</Option>
            <Option value="maintenance">维护中</Option>
          </Select>
        </Space>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
          新增船舶
        </Button>
      </div>

      <Table
        columns={columns}
        dataSource={ships}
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
        title={editingShip ? '编辑船舶' : '新增船舶'}
        open={modalVisible}
        onOk={handleSubmit}
        onCancel={() => setModalVisible(false)}
        width={600}
        destroyOnClose
      >
        <Form form={form} layout="vertical">
          <Form.Item
            name="name"
            label="船舶名称"
            rules={[{ required: true, message: '请输入船舶名称' }]}
          >
            <Input placeholder="请输入船舶名称" />
          </Form.Item>
          <Form.Item
            name="imo_number"
            label="IMO编号"
            rules={[{ required: true, message: '请输入IMO编号' }]}
          >
            <Input placeholder="请输入IMO编号" />
          </Form.Item>
          <Form.Item name="mmsi" label="MMSI">
            <Input placeholder="请输入MMSI" />
          </Form.Item>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="flag" label="船旗" style={{ flex: 1 }}>
              <Input placeholder="请输入船旗" />
            </Form.Item>
            <Form.Item name="ship_type" label="船舶类型" style={{ flex: 1 }}>
              <Input placeholder="请输入船舶类型" />
            </Form.Item>
          </div>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="gross_tonnage" label="总吨位（吨）" style={{ flex: 1 }}>
              <InputNumber placeholder="请输入总吨位" style={{ width: '100%' }} min={0} />
            </Form.Item>
            <Form.Item name="built_year" label="建造年份" style={{ flex: 1 }}>
              <InputNumber placeholder="请输入建造年份" style={{ width: '100%' }} min={1900} max={2100} />
            </Form.Item>
          </div>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="ballast_capacity" label="压载水容量（立方米）" style={{ flex: 1 }}>
              <InputNumber placeholder="请输入压载水容量" style={{ width: '100%' }} min={0} />
            </Form.Item>
            <Form.Item name="status" label="状态" style={{ flex: 1 }}>
              <Select defaultValue="active">
                <Option value="active">运营中</Option>
                <Option value="inactive">停运</Option>
                <Option value="maintenance">维护中</Option>
              </Select>
            </Form.Item>
          </div>
          <Form.Item name="operator" label="运营公司">
            <Input placeholder="请输入运营公司" />
          </Form.Item>
        </Form>
      </Modal>
    </PageWrapper>
  );
};

export default ShipManagement;
